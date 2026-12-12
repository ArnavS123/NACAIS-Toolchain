def optimize(inlines, optimize):
    lines = []
    for line in inlines:
        if line == "" or line.startswith("#") or line.startswith("//"):
            continue
        else:
            lines.append(line)
    cleanlines = rem_repeat(lines)
    oplines = conds(cleanlines)
    if optimize:
        return(oplines)
    else:
        return(lines)

# I also need to handle a case where if condA, elif condA
# this only handles elif condA elif condA
def rem_repeat(lines):
    from NACAIS import identify_instr
    save = []
    new = False
    culprit = []
    flag = False
    for line in lines:
        instr, _, _, _ = identify_instr(line, None, None, True)
        if line == "stop":
            save.append(line)
            break
        if instr == "endcond":
            new = False
            if flag == True:
                flag = False
                continue
            flag = False
        if instr[0:2] == "if" or instr[0:4] == "elif":
            if instr[0:2] == "if":
                new = True
                culprit = []
            if (not new and line in culprit) or flag == True:
                flag = True
            else:
                save.append(line)
        else:
            if flag == True:
                continue
            save.append(line)
        culprit.append(line)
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
    ind = 0
    while True:
        try:
            line = lines[ind]
        except IndexError:
            break
        instr, _, op1, op2 = identify_instr(line, None, None, True)
        if "loop until" in line:
            return(lines)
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
            problem = False
        if incond is False:
            skip = False
        
        if op1 not in inps and op2 not in inps:
            if instr[0:2] == "if":
                skip = instr[4] != "T"
                condmatch = not skip
            if line[0:4] == "elif":
                skip = instr[6] != "T"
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





##### TODO #####
# new_nac suffers, add if statements in NACAIS
# amend makefile for optimizer
# improve rem_repeat (suggestion)