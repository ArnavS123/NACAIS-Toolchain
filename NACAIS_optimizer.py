import sys

def optimize(inlines, optimize):
    lines = []
    for line in inlines:
        if line == "" or line.startswith("#") or line.startswith("//"):
            continue
        else:
            lines.append(line)
    if optimize == 0:
        return(lines)
    cleanlines = rem_repeat(lines)
    retlines = conds(cleanlines)
    if optimize == 2:
        ssalines = ssa(retlines)
        cpflines = CPF(ssalines)
        cselines = CSE(cpflines)
        dcelines = DCE(cselines)
        retlines = de_ssa(dcelines)
    return(retlines)

def rem_repeat(lines):
    save = []
    culprit = []
    flag = False
    for line in lines:
        instr = line.split()[0]
        if instr == "endcond":
            if flag == True:
                flag = False
                continue
        if instr == "if" or instr == "elif":
            if instr == "if":
                culprit = []
            condition = "".join(line.split(maxsplit=1)[1].split())
            if (condition in culprit):
                flag = True
            else:
                save.append(line)
                culprit.append(condition)
        else:
            if flag == True:
                continue
            save.append(line)
    return(save)

def conds(lines):
    import re
    from NACAIS import identify_instr
    retlines = []
    inps = []
    op_vars = {}
    incond = False
    skip = False
    condmatch = False
    everskip = False
    problem = False
    ind = 0
    if any(line.split()[0] == "loop" for line in lines):
        return(lines)
    while True:
        try:
            line = lines[ind]
        except IndexError:
            break
        keyword = line.split()[0]
        if incond is False:
            skip = False
        if incond == True and skip == True:
            if keyword != "if" and keyword != "elif" and keyword != "else" and keyword != "endcond":
                ind += 1
                continue
        instr, _, op1, op2 = identify_instr(line, None, None, True, op_vars=op_vars)
        if instr == "stop":
            retlines.append(line)
            break
        if instr[0:9] == "userinput":
            if op2 not in inps:
                inps.append(op2)
            retlines.append(line)
            ind += 1
            continue
        match = re.match(r"^(?:var\s+)?(\w+)\s*=(?!=)\s*(.+)$", line.strip())
        if match:
            dest, rhs = match.groups()
            sources = re.findall(r"\b[A-Za-z_]\w*\b", rhs)
            if problem is True or any(src in inps for src in sources):
                if dest not in inps:
                    inps.append(dest)
            elif dest in inps:
                inps.remove(dest)
        if instr == "endcond":
            if problem is True:
                if skip is False:
                    retlines.append(line)
                if ind + 1 == len(lines) or (lines[ind+1].split()[0] != "elif" and lines[ind+1].split()[0] != "else"):
                    incond = False
                    problem = False
                    skip = False
                ind += 1
                continue
            try:
                if lines[ind+1][0:4] != "elif" and lines[ind+1][0:4] != "else":
                    incond = False
                ind += 1
                continue
            except IndexError:
                ind += 1
                continue
        if keyword == "if":
            incond = True
            everskip = False
            condmatch = False
            problem = False
            skip = False
        if keyword == "if" or keyword == "elif":
            if everskip is True:
                skip = True
            elif problem is True:
                if op1 in inps or op2 in inps:
                    skip = False
                    retlines.append(line)
                elif instr.split("*")[1] == "True":
                    skip = False
                    everskip = True
                    retlines.append("else")
                else:
                    skip = True
            elif op1 in inps or op2 in inps:
                problem = True
                skip = False
                condmatch = False
                if keyword == "elif":
                    line = "if" + line[4:]
                retlines.append(line)
            else:
                skip = instr.split("*")[1] != "True"
                condmatch = not skip
                if condmatch is True:
                    everskip = True
        elif keyword == "else":
            skip = everskip
            if problem is True and skip is False:
                retlines.append(line)
        elif skip is False:
            retlines.append(line)
        ind += 1
    return(retlines)

def ssa_helper(var, seen, versions, op="update"):
    if op == "update":
        if var in versions:
            versions[var] += 1
        else:
            versions[var] = 0
        seen[var] = versions[var]
    try:
        newvar = var + "_" + str(seen[var])
    except KeyError:
        sys.exit(f"Error! Variable '{var}' is not defined!")
    return(newvar)

def ssa(lines):
    import re
    ssalines = []
    seen = {}
    versions = {}
    saved_seen = {}
    branch_states = []
    has_else = False
    if any(line.split()[0] in ("loop", "endloop") for line in lines):
        return(lines)
    if any(line == "stop" for line in lines[:-1]):
        return(lines)
    for i, line in enumerate(lines):
        keyword = line.split()[0]
        if keyword == "if":
            saved_seen = seen.copy()
            branch_states = []
            has_else = False
        elif keyword == "elif" or keyword == "else":
            seen = saved_seen.copy()
            if keyword == "else":
                has_else = True
        if keyword == "if" or keyword == "elif":
            condition = line.split(maxsplit=1)[1]
            condition = re.sub(r"\b[A-Za-z_][A-Za-z0-9_]*\b", lambda m: ssa_helper(m.group(), seen, versions, "read"), condition)
            line = keyword + " " + condition
        elif match := re.fullmatch(r"input\s+([A-Za-z_][A-Za-z0-9_]*)", line):
            dest = ssa_helper(match.group(1), seen, versions)
            line = "input " + dest
        elif match := re.fullmatch(r"var\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)", line):
            dest, rhs = match.groups()
            rhs = re.sub(r"\b[A-Za-z_][A-Za-z0-9_]*\b", lambda m: ssa_helper(m.group(), seen, versions, "read"), rhs)
            dest = ssa_helper(dest, seen, versions)
            line = "var " + dest + " = " + rhs
        elif match := re.fullmatch(r'(disp\s+(?:".*"\s+)?)([A-Za-z_][A-Za-z0-9_]*)', line):
            prefix, var = match.groups()
            line = prefix + ssa_helper(var, seen, versions, "read")
        ssalines.append(line)
        if keyword == "endcond":
            branch_states.append(seen.copy())
            if i + 1 < len(lines) and (lines[i+1].split()[0] == "elif" or lines[i+1].split()[0] == "else"):
                continue
            if has_else is False:
                branch_states.append(saved_seen.copy())
            seen = {}
            for var in branch_states[0]:
                if not all(var in state for state in branch_states):
                    continue
                nums = [state[var] for state in branch_states]
                if all(num == nums[0] for num in nums):
                    seen[var] = nums[0]
                else:
                    args = [var + "_" + str(num) for num in nums]
                    dest = ssa_helper(var, seen, versions)
                    ssalines.append("var " + dest + " = phi(" + ", ".join(args) + ")")
    return(ssalines)

def de_ssa(lines):
    import re
    retlines = []
    if any(line.split()[0] in ("loop", "endloop") for line in lines):
        return(lines)
    if any(line == "stop" for line in lines[:-1]):
        return(lines)
    for line in lines:
        keyword = line.split()[0]
        if keyword == "if" or keyword == "elif":
            condition = line.split(maxsplit=1)[1]
            condition = re.sub(r"\b[A-Za-z_][A-Za-z0-9_]*_\d+\b", lambda m: m.group().rsplit("_", 1)[0], condition)
            line = keyword + " " + condition
        elif match := re.fullmatch(r"input\s+([A-Za-z_][A-Za-z0-9_]*)", line):
            dest = match.group(1).rsplit("_", 1)[0]
            line = "input " + dest
        elif match := re.fullmatch(r"var\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)", line):
            dest, rhs = match.groups()
            if rhs.startswith("phi("):
                continue
            dest = dest.rsplit("_", 1)[0]
            rhs = re.sub(r"\b[A-Za-z_][A-Za-z0-9_]*_\d+\b", lambda m: m.group().rsplit("_", 1)[0], rhs)
            line = "var " + dest + " = " + rhs
        elif match := re.fullmatch(r'(disp\s+(?:".*"\s+)?)([A-Za-z_][A-Za-z0-9_]*)', line):
            prefix, var = match.groups()
            line = prefix + var.rsplit("_", 1)[0]
        retlines.append(line)
    return(retlines)

def CPF_helper(op, constants):
    import re
    if re.fullmatch(r"-?\d+", op):
        return(int(op))
    else:
        return(constants.get(op))

def CPF(lines):
    import re
    from NACAIS import operate
    retlines = []
    constants = {}
    if any(line.split()[0] in ("loop", "endloop") for line in lines):
        return(lines)
    if any(line == "stop" for line in lines[:-1]):
        return(lines)
    for line in lines:
        if match := re.fullmatch(r"var\s+([A-Za-z_]\w*)\s*=\s*(.+)", line):
            dest, rhs = match.groups()
            result = None
            if match_phi := re.fullmatch(r"phi\((.+)\)", rhs):
                args = [CPF_helper(arg.strip(), constants) for arg in match_phi.group(1).split(",")]
                if args[0] is not None and all(arg == args[0] for arg in args):
                    constants[dest] = args[0]
                retlines.append(line)
                continue
            if match_op := re.fullmatch(r"([A-Za-z_]\w*|-?\d+)\s*(<<|>>|[+\-*&|^])\s*([A-Za-z_]\w*|-?\d+)", rhs):
                op1, op, op2 = match_op.groups()
                val1 = CPF_helper(op1, constants)
                val2 = CPF_helper(op2, constants)
                if val1 is not None and val2 is not None:
                    result, _ = operate(val1, val2, op)
            else:
                result = CPF_helper(rhs, constants)
            if result is not None:
                constants[dest] = result
                line = "var " + dest + " = " + str(result)
        retlines.append(line)
    return(retlines)

def CSE(lines):
    import re
    retlines = []
    exprs = {}
    aliases = {}
    last_defs = {}
    phi_vars = set()
    saved_exprs = {}
    saved_aliases = {}
    if any(line.split()[0] in ("loop", "endloop") for line in lines):
        return(lines)
    if any(line == "stop" for line in lines[:-1]):
        return(lines)
    for line in lines:
        if match := re.match(r"^(?:var|input)\s+([A-Za-z_]\w*)", line):
            var = match.group(1)
            last_defs[var.rsplit("_", 1)[0]] = var
        if match := re.fullmatch(r"var\s+[A-Za-z_]\w*\s*=\s*phi\((.+)\)", line):
            phi_vars.update(arg.strip() for arg in match.group(1).split(","))
    for line in lines:
        keyword = line.split()[0]
        if keyword == "if":
            saved_exprs = exprs.copy()
            saved_aliases = aliases.copy()
        elif keyword in ("elif", "else", "endcond"):
            exprs = saved_exprs.copy()
            aliases = saved_aliases.copy()
        if keyword in ("if", "elif"):
            condition = line.split(maxsplit=1)[1]
            condition = re.sub(r"\b[A-Za-z_]\w*\b", lambda m: aliases.get(m.group(), m.group()), condition)
            line = keyword + " " + condition
        elif match := re.fullmatch(r"var\s+([A-Za-z_]\w*)\s*=\s*(.+)", line):
            dest, rhs = match.groups()
            if rhs.startswith("phi("):
                retlines.append(line)
                continue
            rhs = re.sub(r"\b[A-Za-z_]\w*\b", lambda m: aliases.get(m.group(), m.group()), rhs)
            if match_op := re.fullmatch(r"([A-Za-z_]\w*|-?\d+)\s*(<<|>>|[+\-*&|^])\s*([A-Za-z_]\w*|-?\d+)", rhs):
                op1, op, op2 = match_op.groups()
                if op in ("+", "*", "&", "|", "^"):
                    op1, op2 = sorted((op1, op2))
                expr = (op1, op, op2)
                if expr in exprs and dest not in phi_vars:
                    aliases[dest] = exprs[expr]
                    continue
                if last_defs[dest.rsplit("_", 1)[0]] == dest:
                    exprs[expr] = dest
            line = "var " + dest + " = " + rhs
        elif match := re.fullmatch(r'(disp\s+(?:".*"\s+)?)([A-Za-z_]\w*)', line):
            prefix, var = match.groups()
            line = prefix + aliases.get(var, var)
        retlines.append(line)
    return(retlines)

def DCE(lines):
    import re
    retlines = []
    needed = set()
    protected = set()
    first_defs = {}
    branch_vars = set()
    incond = False
    if any(line.split()[0] in ("loop", "endloop") for line in lines):
        return(lines)
    if any(line == "stop" for line in lines[:-1]):
        return(lines)
    for line in lines:
        keyword = line.split()[0]
        if keyword in ("if", "elif", "else"):
            incond = True
        elif keyword == "endcond":
            incond = False
        elif match := re.fullmatch(r"var\s+([A-Za-z_]\w*)\s*=\s*(.+)", line):
            dest, rhs = match.groups()
            if rhs.startswith("phi("):
                continue
            base = dest.rsplit("_", 1)[0]
            if incond:
                branch_vars.add(base)
                if base not in first_defs:
                    protected.add(dest)
            else:
                first_defs.setdefault(base, dest)
        elif match := re.fullmatch(r"input\s+([A-Za-z_]\w*)", line):
            dest = match.group(1)
            base = dest.rsplit("_", 1)[0]
            if incond:
                branch_vars.add(base)
            else:
                first_defs.setdefault(base, dest)
    for base in branch_vars:
        if base in first_defs:
            protected.add(first_defs[base])
    for line in reversed(lines):
        keyword = line.split()[0]
        if match := re.fullmatch(r"var\s+([A-Za-z_]\w*)\s*=\s*(.+)", line):
            dest, rhs = match.groups()
            if dest not in needed and dest not in protected:
                continue
            needed.discard(dest)
            if rhs.startswith("phi("):
                rhs = rhs[4:-1]
            needed.update(re.findall(r"\b[A-Za-z_]\w*\b", rhs))
        elif match := re.fullmatch(r"input\s+([A-Za-z_]\w*)", line):
            needed.discard(match.group(1))
        elif match := re.fullmatch(r'(disp\s+(?:".*"\s+)?)([A-Za-z_]\w*)', line):
            needed.add(match.group(2))
        elif keyword in ("if", "elif"):
            needed.update(re.findall(r"\b[A-Za-z_]\w*\b", line.split(maxsplit=1)[1]))
        retlines.append(line)
    return(retlines[::-1])