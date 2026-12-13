"""
import re
import sys
from NACAIS_optimizer import optimize

ALUOPS = {
    "ADD":  0b000,
    "SUB":  0b001,
    "AND":  0b010,
    "OR":   0b011,
    "XOR":  0b100,
    "SL":   0b101,
    "SR":   0b110,
    "MUL":  0b111,

    "ADDI": 0b000,
    "SUBI": 0b001,
    "ANDI": 0b010,
    "ORI":  0b011,
    "XORI": 0b100,
    "SLI":  0b101,
    "SRI":  0b110,
    "MULI": 0b111,

    "BEQ":  0b000,
    "BNE":  0b001,
    "BGT":  0b010,
    "BLT":  0b011,
    "BGE":  0b100,
    "BLE":  0b101
}

vars = {}
temp_vars = {}

available_regs = set([0,1,2,3,4,5,6])
curr_regs = {}
temp_curr_regs = {}
reg_cntr = 0
temp_available_regs = available_regs.copy()
temp_reg_cntr = reg_cntr

tf = False
latch = False
elsestop = False
currelse = False
condstart = (False, False)

ifptr = 0
elifptr = 0
elseptr = 0
loopptr = 0
endcondptr = 0
has_else = []

def update_ptr(type):
    global ifptr
    global elifptr
    global elseptr
    global loopptr
    global endcondptr
    if type[0:2] == "if":
        ifptr += 1
        return(True, "if", ifptr, True)
    elif type[0:4] == "elif":
        elifptr += 1
        return(True, "elif", elifptr, True)
    elif type[0:4] == "else":
        elseptr += 1
        return(True, "else", elseptr, True)
    elif type == "loopcond":
        loopptr += 1
        return(False, "loop", loopptr, False)
    elif type == "end_cond":
        endcondptr += 1
        return(False, "end_cond", endcondptr, False)
    return(False, None, None, None)

def update_reg_cntr():
    global reg_cntr
    reg_cntr = (reg_cntr + 1) % 7
    return

def get_reg(var_name, bypass=False):
    global reg_cntr
    existing = find_reg(var_name)
    if existing is not None:
        return(existing)
    if reg_cntr not in available_regs:
        print("Error: No more registers available.")
        sys.exit(1)
    available_regs.remove(reg_cntr)
    reg = reg_cntr
    update_reg_cntr()
    return(reg)

def find_reg(var_name):
    for reg, data in curr_regs.items():
        if data[0] == var_name:
            return(reg)
    return(None)

def operate(oper1, oper2, op):
    res = 0
    type = ""
    if op == "+":
        res = oper1 + oper2
        type = "add"
    elif op == "-":
        res = oper1 - oper2
        type = "sub"
    elif op == "&":
        res = oper1 & oper2
        type = "and"
    elif op == "|":
        res = oper1 | oper2
        type = "or"
    elif op == "^":
        res = oper1 ^ oper2
        type = "xor"
    elif op == "<<":
        res = oper1 << oper2
        type = "sl"
    elif op == ">>":
        res = oper1 >> oper2
        type = "sr"
    elif op == "*":
        res = oper1 * oper2
        type = "mul"
    else:
        print(f"Error: Unknown compute operation: '{op}'")
        sys.exit(1)
    return(res, type)

def cond_op_matcher(oper1, oper2, op, lc=False):
    if lc is False:
        if op == "==":
            return("bne", oper1 == oper2)
        elif op == "!=":
            return("beq", oper1 != oper2)
        elif op == ">":
            return("ble", oper1 > oper2)
        elif op == "<":
            return("bge", oper1 < oper2)
        elif op == ">=":
            return("blt", oper1 >= oper2)
        elif op == "<=":
            return("bgt", oper1 <= oper2)
    else:
        if op == "==":
            return("beq", oper1 == oper2)
        elif op == "!=":
            return("bne", oper1 != oper2)
        elif op == ">":
            return("bgt", oper1 > oper2)
        elif op == "<":
            return("blt", oper1 < oper2)
        elif op == ">=":
            return("bge", oper1 >= oper2)
        elif op == "<=":
            return("ble", oper1 <= oper2)

    print(f"Error: Unknown condition operation: '{op}'")
    sys.exit(1)
    return(None, False)

def cond_matcher(cond, lc=False, op_bypass=False):
    tf = False
    type = None
    oper1 = None
    oper2 = None

    # May not work
    # if match_digit := re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*(.)(.?)\s*(\d+)$", cond):
    #     oper1 = match_digit.group(1)
    #     oper2 = match_digit.group(4)
    #     op = match_digit.group(2) + match_digit.group(3)
    #     if oper1 in vars:
    #         type, tf = cond_op_matcher(oper1, oper2, op)

    if match_var := re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*(.)(.?)\s*([a-zA-Z_][a-zA-Z0-9_]*)$", cond):
        oper1 = match_var.group(1)
        oper2 = match_var.group(4)
        if (match_var.group(2) == ">" or match_var.group(2) == "<") and match_var.group(3) != "=":
            op = match_var.group(2)
        else:
            op = match_var.group(2) + match_var.group(3)
        if oper1 in vars and oper2 in vars:
            type, tf = cond_op_matcher(vars[oper1], vars[oper2], op, lc)
    
    if op_bypass is True:
        return(type, tf, oper1, oper2)
    else:
        return(type, tf, get_reg(oper1), get_reg(oper2))

def identify_instr(line, retvars=False, bypass=False, op_bypass=False) -> str:
    if match_input := re.match(r"^input\s+([a-zA-Z_][a-zA-Z0-9_]*)$", line):
        var_name = match_input.group(1)
        if bypass == True:
            this_reg = get_reg(var_name)
            userinput = vars[var_name]
        elif op_bypass == True:
            return("userinput", None, None, var_name)
        else:
            this_reg = get_reg(var_name)
            userinput = int(input(f"Enter value for variable {var_name}: "))
        vars[var_name] = userinput
        # this_reg = get_reg(var_name)
        curr_regs[this_reg] = (var_name, userinput)
        return("userinput", this_reg, None, userinput)

    if match_assign := re.match(r"^var\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(-?\d+)$", line):
        var_name = match_assign.group(1)
        var_value = int(match_assign.group(2))
        vars[var_name] = var_value
        this_reg = get_reg(var_name)
        curr_regs[this_reg] = (var_name, var_value)
        return("assign", this_reg, None, var_value)
    if match_assign := re.match(r"^var\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*([a-zA-Z_][a-zA-Z0-9_]*)$", line):
        var_name = match_assign.group(1)
        var_name2 = match_assign.group(2)
        if var_name2 in vars:
            var_value = vars[var_name2]
        elif op_bypass == True:
            return("assign", None, var_name, var_name2)
        else:
            print(f"Error: Variable '{var_name2}' not defined.")
            sys.exit(1)
        vars[var_name] = var_value
        this_reg = get_reg(var_name)
        curr_regs[this_reg] = (var_name, var_value)
        return("assign", this_reg, None, var_value)

    if match_print := re.match(r"^disp\s+([a-zA-Z_][a-zA-Z0-9_]*)$", line):
        if bypass == True or op_bypass == True:
            return("print", None, None, None)
        else:
            var_name = match_print.group(1)
            if var_name in vars:
                print(vars[var_name])
            elif op_bypass == True:
                return("print", None, None, None)
            else:
                print(f"Error: Variable '{var_name}' not defined.")
                sys.exit(1)
            return("print", None, None, None)
    if match_print := re.match(r"^disp\s+\"(.*)\"\s+([a-zA-Z_][a-zA-Z0-9_]*)$", line):
        if bypass == True or op_bypass == True:
            return("print", None, None, None)
        else:
            var_name = match_print.group(2)
            if var_name in vars:
                print(match_print.group(1) + str(vars[var_name]))
            elif op_bypass == True:
                return("print", None, None, None)
            else:
                print(f"Error: Variable '{var_name}' not defined.")
                sys.exit(1)
            return("print", None, None, None)
    if match_print := re.match(r"^disp\s+\"(.*)\"$", line):
        if bypass == True or op_bypass == True:
            return("print", None, None, None)
        else:
            print(match_print.group(1))
            return("print", None, None, None)

    if match_op := re.match(r"^var\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*(.)(\3?)\s*([a-zA-Z_][a-zA-Z0-9_]*)$", line):
        var_name = match_op.group(1)
        operand1 = match_op.group(2)
        op = match_op.group(3) + match_op.group(4)
        operand2 = match_op.group(5)
        if operand1 in vars and operand2 in vars:
            vars[var_name], instr_type = operate(vars[operand1], vars[operand2], op)
        else:
            if operand1 not in vars:
                if op_bypass == True:
                    _, instr_type = operate(0, 0, op)
                    return(str('valid'+instr_type), None, None, None)
                print(f"Error: Variable '{operand1}' not defined.")
                sys.exit(1)
            if operand2 not in vars:
                if op_bypass == True:
                    _, instr_type = operate(0, 0, op)
                    return(str('valid'+instr_type), None, None, None)
                print(f"Error: Variable '{operand2}' not defined.")
                sys.exit(1)
        this_reg = get_reg(var_name)
        curr_regs[this_reg] = (var_name, vars[var_name])
        return(str('valid'+instr_type), this_reg, find_reg(operand1), find_reg(operand2))

    if match_opi1 := re.match(r"^var\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*(.)(\3?)\s*(-?\d+)$", line):
        var_name = match_opi1.group(1)
        operand1 = match_opi1.group(2)
        op = match_opi1.group(3) + match_opi1.group(4)
        operand2 = int(match_opi1.group(5))
        if operand1 in vars:
            vars[var_name], instr_type = operate(vars[operand1], operand2, op)
        else:
            if operand1 not in vars:
                if op_bypass == True:
                    _, instr_type = operate(0, 0, op)
                    return(str('valid'+instr_type+'i1'), None, None, None)
                print(f"Error: Variable '{operand1}' not defined.")
                sys.exit(1)
        this_reg = get_reg(var_name)
        curr_regs[this_reg] = (var_name, vars[var_name])
        return(str('valid'+instr_type+'i1'), this_reg, find_reg(operand1), operand2)
    if match_opi2 := re.match(r"^var\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(-?\d+)\s*(.)(\3?)\s*([a-zA-Z_][a-zA-Z0-9_]*)$", line):
        var_name = match_opi2.group(1)
        operand1 = int(match_opi2.group(2))
        op = match_opi2.group(3) + match_opi2.group(4)
        operand2 = match_opi2.group(5)
        if operand2 in vars:
            vars[var_name], instr_type = operate(operand1, vars[operand2], op)
        else:
            if operand2 not in vars:
                if op_bypass == True:
                    _, instr_type = operate(0, 0, op)
                    return(str('valid'+instr_type+'i2'), None, None, None)
                print(f"Error: Variable '{operand2}' not defined.")
                sys.exit(1)
        this_reg = get_reg(var_name)
        curr_regs[this_reg] = (var_name, vars[var_name])
        return(str('valid'+instr_type+'i2'), this_reg, operand1, find_reg(operand2))
    
    if match_loopnum := re.match(r"^loop\s+(\d+)$", line):
        loop_count = int(match_loopnum.group(1))
        return("loopnum", None, None, loop_count)
    
    if match_loopcond := re.match(r"^loop\s+until\s+(.+)$", line):
        condition = match_loopcond.group(1)
        type, tf, op1, op2 = cond_matcher(condition, True)
        if retvars is True:
            return(tf, type, op1, op2,)
        else:
            return("loopcond", type, op1, op2)
    
    if match_endloop := re.match(r"^endloop$", line):
        return("endloop", None, None, None)
    
    if match_ifs := re.match(r"^if\s+(.+)$", line):
        condition = match_ifs.group(1)
        type, tf, op1, op2 = cond_matcher(condition, False, op_bypass)
        return("ifs*"+str(tf), type, op1, op2)
    if match_elifs := re.match(r"^elif\s+(.+)$", line):
        condition = match_elifs.group(1)
        type, tf, op1, op2 = cond_matcher(condition, False, op_bypass)
        return("elifs*"+str(tf), type, op1, op2)
    if match_elses := re.match(r"^else$", line):
        return("elses", None, None, None)
    if match_endcond := re.match(r"^endcond$", line):
        return("endcond", None, None, None)

    if match_fin := re.match(r"^stop$", line):
        return("stop", None, None, None)

    print("Error: Unrecognized instruction: " + line)
    sys.exit(1)

def create_asm(instr, dest_reg, op1, op2, jumpval=0, bypass=False) -> str:
    asm = ""

    if instr == "assign" or instr == "userinput":
        if bypass == True:
            asm = "addi x{dest_reg}, x7, {value}#userinput".format(dest_reg=dest_reg, value=op2)
        else:
            asm = "addi x{dest_reg}, x7, {value}".format(dest_reg=dest_reg, value=op2)

    if instr[0:5] == "valid":
        extra_space = "   " if instr[5:] == "or" or instr[5:] == "sr" or instr[5:] == "sl" else "  "
        asm = "{this_instr}{es}x{dest_reg}, x{op1}, x{op2}".format(this_instr=instr[5:], es=extra_space, dest_reg=dest_reg, op1=op1, op2=op2)

    if instr[0:5] == "valid" and instr[-2] == "i":
        extra_space = "  " if instr[5:-1] == "ori" or instr[5:-1] == "sri" or instr[5:-1] == "sli" else " "
        if instr[-1] == "1":
            asm = "{this_instr}{es}x{dest_reg}, x{op1}, {value}".format(this_instr=instr[5:-1], es=extra_space, dest_reg=dest_reg, op1=op1, value=op2)
        if instr[-1] == "2":
            asm = "{this_instr}{es}x{dest_reg}, x{op2}, {value}".format(this_instr=instr[5:-1], es=extra_space, dest_reg=dest_reg, op2=op2, value=op1)

    if instr == "ifs" or instr == "elifs" or instr == "loopcond":
        extra_space = "  "
        # asm = "{this_instr}{es}x{op1}, x{op2}, {label} # {instr}".format(this_instr=dest_reg, es=extra_space, op1=op1, op2=op2, label=jumpval, instr=instr[:-1])
        asm = "{this_instr}{es}x{op1}, x{op2}, {label}".format(this_instr=dest_reg, es=extra_space, op1=op1, op2=op2, label=jumpval)

    return(asm)

def remove_redundant_jumps(asm_lines):
    cleaned = []
    i = 0

    while i < len(asm_lines):
        line = asm_lines[i]

        match = re.match(r"^jal\s+[xXrR]7,\s*([a-zA-Z_][a-zA-Z0-9_]*)$", line)

        if match and i + 1 < len(asm_lines):
            target_label = match.group(1)
            next_line = asm_lines[i + 1].strip()
            if next_line == f"{target_label}:":
                i += 1
                continue

        cleaned.append(line)
        i += 1

    return(cleaned)

def compile(input, output_asm, optim):
    with open("NACAIS code/" + input, "r") as file:
        lines = file.readlines()

    initlines = [line.strip() for line in lines]
    asm = []
    asmfinal = []
    savei = 0
    savei_if = 0
    endi = 0
    endi_if = 0
    loop_count = 0
    dont = False
    sizecond = 0
    sizeconds = []
    anycond = False
    current_has_else = False
    loopcond_savei = 0
    loopcond_endi = 0
    loopcond_num = 0
    branch_taken = False
    branch_active = False
    global vars
    global temp_vars
    global curr_regs
    global temp_curr_regs
    global tf
    global latch
    global elsestop
    global currelse
    global available_regs
    global temp_available_regs
    global reg_cntr
    global temp_reg_cntr
    global condstart
    global endcondptr
    global elseptr
    global has_else
    
    lines = optimize(initlines, optim)

    for i, line in enumerate(lines):
        if line == "" or line.startswith("#") or line.startswith("//"):
            continue

        if line.split()[0] == "disp" and savei_if != 0 and not branch_active:
            instr, dest_reg, op1, op2 = identify_instr(line, False, True)
        else:
            instr, dest_reg, op1, op2 = identify_instr(line)

        if instr.startswith("ifs*"):
            branch_taken = False
            branch_active = instr.endswith("*True")
            branch_taken = branch_active
        elif instr.startswith("elifs*"):
            branch_active = not branch_taken and instr.endswith("*True")
            branch_taken = branch_taken or branch_active
        elif instr == "elses":
            branch_active = not branch_taken
            branch_taken = True

        if instr == "elses":
            current_has_else = True

        if (instr[0:2] == "if" and condstart[1] is False) or instr[0:4] == "elif" or instr[0:4] == "else":
            condstart = (True, False)
        if instr == "endcond":
            condstart = (condstart[0], True)
        if condstart[0] is True and condstart[1] is True and not (instr[0:4] == "elif" or instr[0:4] == "else" or instr == "endcond"):
            _, name, val, _ = update_ptr("end_cond")
            asm.append(f"{name}_{val}:")
            condstart = (False, False)
            sizeconds.append(sizecond)
            has_else.append(current_has_else)
            sizecond = 0
            current_has_else = False
        if (instr[0:2] == "if" and condstart[1] is False) or instr[0:4] == "elif" or instr[0:4] == "else":
            condstart = (True, False)
        if instr == "stop":
            asm.append("halt")
            break
        done, ptrtype, ptrnum, updatesizecond = update_ptr(instr)
        if done is True:
            anycond = True
            if ptrtype != "if":
                asm.append(f"{ptrtype}_{ptrnum}:")
        if updatesizecond is True:
            sizecond += 1

        loop_ended = 0

        ### LOOP (COND)
        if instr == "loopcond":
            loopcond_savei = i
            loopcond_num += 1

        if instr == "endloop" and loopcond_savei != 0:
            loopcond_endi = i

        if loopcond_savei != 0 and loopcond_endi != 0:
            loop_lines = lines[loopcond_savei+1:loopcond_endi]

            loop_start_label = f"lc_loop_{loopcond_num}"
            loop_done_label = f"lc_done_{loopcond_num}"

            loop_instr, loop_dest_reg, loop_op1, loop_op2 = identify_instr(lines[loopcond_savei])

            asm.append(f"{loop_start_label}:")
            asm.append(create_asm(loop_instr, loop_dest_reg, loop_op1, loop_op2, loop_done_label))
            
            inpdet = False
            for loop_line in loop_lines:
                if "input" in loop_line:
                    inpdet = True
                    break
            for loop_line in loop_lines:
                body_instr, body_dest_reg, body_op1, body_op2 = identify_instr(loop_line, False, inpdet)
                asm.append(create_asm(body_instr, body_dest_reg, body_op1, body_op2, 0, inpdet))

            asm.append(f"jal  x7, {loop_start_label}")
            asm.append(f"{loop_done_label}:")

            lctf, _, _, _ = identify_instr(lines[loopcond_savei], True)
            while lctf is False:
                for loop_line in loop_lines:
                    _, _, _, _ = identify_instr(loop_line)
                lctf, _, _, _ = identify_instr(lines[loopcond_savei], True)

            loopcond_savei = 0
            loopcond_endi = 0
            loop_ended = 1

            for i, line in enumerate(asm):
                if "#userinput" in line:
                    match = re.search(r"addi x(\d+), x7, (-?\d+)#userinput", line)
                    register = match.group(1)
                    asm[i] = f"addi x{register}, x7, {curr_regs[int(register)][1]}"
        ### LOOP (COND)

        ### LOOP (NUM)
        if instr == "loopnum":
            savei = i
            loop_count = int(op2) - 1
        if instr == "endloop":
            endi = i

        if savei != 0 and endi != 0:
            loop_lines = lines[savei+1:endi]
            for _ in range(loop_count):
                for loop_line in loop_lines:
                    instr, dest_reg, op1, op2 = identify_instr(loop_line)
                    asm.append(create_asm(instr, dest_reg, op1, op2))
            savei = 0
            endi = 0
            loop_count = 0
            loop_ended = 1
        ### LOOP (NUM)

        ### IF
        currelse = True if instr == "elses" else currelse
        elsestop = False if instr[0:3] == "ifs" else elsestop
        index = instr.find("*")
        tf = True if instr[index+1:] == "True" and index != -1 else False
        elsestop = True if tf is True else elsestop
        latch = True if index != -1 and tf is False else latch
        if instr == "endcond" and (latch is True or (currelse is True and elsestop is True)):
            vars = temp_vars.copy()
            curr_regs = temp_curr_regs.copy()
            available_regs = temp_available_regs.copy()
            reg_cntr = temp_reg_cntr
        if instr == "endcond":
            latch = False
            currelse = False
        instr = instr[:index] if index != -1 else instr
        if instr == "ifs" or instr == "elifs" or instr == "elses":
            savei_if = i
        if instr == "endcond":
            endi_if = i

        if savei_if != 0 and endi_if != 0:
            cond_lines = lines[savei_if:endi_if+1]
            jlabel = "labelxyz"
            for cond_line in cond_lines:
                if cond_line.split()[0] == "disp":
                    instr, dest_reg, op1, op2 = identify_instr(cond_line, False, True)
                else:
                    instr, dest_reg, op1, op2 = identify_instr(cond_line)
                currelse = True if instr == "elses" else currelse
                elsestop = False if instr[0:3] == "ifs" else elsestop
                index = instr.find("*")
                tf = True if instr[index+1:] == "True" and index != -1 else False
                elsestop = True if tf is True else elsestop
                latch = True if index != -1 and tf is False else latch
                if instr == "endcond" and (latch is True or (currelse is True and elsestop is True)):
                    vars = temp_vars.copy()
                    curr_regs = temp_curr_regs.copy()
                    available_regs = temp_available_regs.copy()
                    reg_cntr = temp_reg_cntr
                if instr == "endcond":
                    latch = False
                    if currelse is False:
                        asm.append(f"jal  x7, end_cond_{endcondptr+1}")
                    currelse = False
                instr = instr[:index] if index != -1 else instr
                asm.append(create_asm(instr, dest_reg, op1, op2, jlabel))
            savei_if = 0
            endi_if = 0
        ### IF

        if (savei_if == 0 and loopcond_savei == 0) and dont is False and loop_ended != 1:
            asm.append(create_asm(instr, dest_reg, op1, op2))
            dont = False
        else:
            dont = True if savei_if != 0 or loopcond_savei != 0 else False

        if latch is False and not (currelse is True and elsestop is True):
            temp_vars = vars.copy()
            temp_curr_regs = curr_regs.copy()
            temp_available_regs = available_regs.copy()
            temp_reg_cntr = reg_cntr

    asm = [asm_line for asm_line in asm if asm_line]
    cond_counter = 1
    condptr = 0
    elifcounter = 0
    nlabelxyz = ""
    specialcase = False
    elseptr = 0

    for i, line in enumerate(asm):
        if anycond is True:
            nlabelxyz = ""
            if sizeconds[condptr] == 1: # if (only)
                nlabelxyz = f"end_cond_{condptr+1}"
                specialcase = True
            if (sizeconds[condptr] != 1 and cond_counter == sizeconds[condptr]): # last
                nlabelxyz = f"end_cond_{condptr+1}"
            if re.match(r"^(b.+)labelxyz$", line):
                if has_else[condptr] and cond_counter == sizeconds[condptr] - 1:
                    nlabelxyz = f"else_{elseptr+1}"
                elif cond_counter < sizeconds[condptr]:
                    nlabelxyz = f"elif_{elifcounter+1}"
                else:
                    nlabelxyz = f"end_cond_{condptr+1}"
            if match := re.match(r"^(b.+)labelxyz$", line):
                was_last = cond_counter == sizeconds[condptr] or (has_else[condptr] and cond_counter == sizeconds[condptr] - 1)
                line = match.group(1) + nlabelxyz
                if nlabelxyz[0:4] == "else":
                    _, _, _, _ = update_ptr("else")
                if nlabelxyz[0:4] == "elif":
                    elifcounter += 1
                if was_last:
                    condptr += 1
                    if condptr == len(sizeconds):
                        condptr -= 1
                    cond_counter = 1
                else:
                    cond_counter += 1
        asmfinal.append(line)
        if anycond is True and specialcase is True:
            if specialmatch := re.match(r"^(jal  x7,.+)$", line):
                asmfinal.remove(specialmatch.group(1))
                specialcase = False

    asmfinal = remove_redundant_jumps(asmfinal)

    with open("asm/" + output_asm, "w") as file:
        for asm_line in asmfinal:
            file.write(f"{asm_line}\n")
    return

if __name__ == "__main__":
    if len(sys.argv) > 3:
        sys.exit(1)

    try:
        optimization = "-O" == sys.argv[2]
    except IndexError:
        optimization = False
    compile(sys.argv[1], sys.argv[1].split("_nac.")[0] + "_asm.txt", optimization)
"""