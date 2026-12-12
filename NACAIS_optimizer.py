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
        if incond == True and skip == True and problem == False:
            if keyword != "if" and keyword != "elif" and keyword != "else" and keyword != "endcond":
                ind += 1
                continue
        instr, _, op1, op2 = identify_instr(line, None, None, True)
        if instr == "stop":
            retlines.append(line)
            break
        if instr[0:9] == "userinput":
            inps.append(op2)
            retlines.append(line)
            ind += 1
            continue
        match = re.match(r"^(?:var\s+)?(\w+)\s*=(?!=)\s*(.+)$", line.strip())
        if match:
            dest, rhs = match.groups()
            sources = re.findall(r"\b[A-Za-z_]\w*\b", rhs)
            if any(src in inps for src in sources):
                if dest not in inps:
                    inps.append(dest)
        if instr == "endcond":
            if problem is True:
                retlines.append(line)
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
        if instr[0:2] == "if":
            incond = True
            everskip = False
            condmatch = False
            problem = False
        if incond is False:
            skip = False
        
        if op1 not in inps and op2 not in inps:
            if instr[0:2] == "if":
                skip = instr[4] != "T"
                condmatch = not skip
            if line[0:4] == "elif":
                skip = everskip or instr[6] != "T"
                condmatch = not skip
        else:
            problem = True
        if condmatch is True:
            everskip = True

        if instr[0:4] == "else":
            if everskip is True:
                while line != "endcond":
                    ind += 1
                    try:
                        line = lines[ind]
                    except IndexError:
                        break
                continue
            else:
                skip = False

        if skip is False:
            if instr[0:2] != "if" and instr[0:4] != "elif" and instr[0:4] != "else":
                retlines.append(line)
            elif instr[0:4] == "else" and problem is True:
                retlines.append(line)
            else:
                if op1 in inps or op2 in inps:
                    retlines.append(line)

        ind += 1
    return(retlines)