import sys

def optimize(inlines, optimize):
    lines = []
    for line in inlines:
        if line == "" or line.startswith("#") or line.startswith("//"):
            continue
        else:
            lines.append(line)
    if not optimize:
        return(lines)
    cleanlines = rem_repeat(lines)
    oplines = conds(cleanlines)
    ssalines = ssa(oplines)
    return(oplines)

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
        instr, _, op1, op2 = identify_instr(line, None, None, True)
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

def ssa_helper(var, seen, op="update"):
    try:
        test = seen[var]
    except KeyError:
        sys.exit(f"Error! Variable ${var} is not defined!")
    if (op == "update"):
        if var in seen:
            seen[var] += 1
        else:
            seen[var] = 0
    newvar = var + "_" + str(seen[var])
    return(newvar)

def ssa(lines):
    import re
    ssalines = []
    seen = {}
    if any(line.split()[0] in ("if", "elif", "else", "endcond", "loop", "endloop") for line in lines):
        return(lines)
    for line in lines:
        if match := re.fullmatch(r"input\s+([A-Za-z_][A-Za-z0-9_]*)", line):
            dest = ssa_helper(match.group(1), seen)
            line = "input " + dest
        elif match := re.fullmatch(r"var\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)", line):
            dest, rhs = match.groups()
            rhs = re.sub(r"\b[A-Za-z_][A-Za-z0-9_]*\b", lambda m: ssa_helper(m.group(), seen, "read"), rhs)
            dest = ssa_helper(dest, seen)
            line = "var " + dest + " = " + rhs
        elif match := re.fullmatch(r'(disp\s+(?:".*"\s+)?)([A-Za-z_][A-Za-z0-9_]*)', line):
            prefix, var = match.groups()
            line = prefix + ssa_helper(var, seen, "read")
        ssalines.append(line)
    return(ssalines)