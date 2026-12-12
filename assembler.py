import re
import sys

R_t = 0b00
I_t = 0b01
BJ_t = 0b10
LS_t = 0b11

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

true_i = []

def encode_instr(aluop, op_type, misc, rd, rs1, rs2):
    return((rs2 << 13) | (rs1 << 10) | (rd << 7) | (misc << 5) | (op_type << 3) | aluop)

def strip_and_parse_instr(instr):
    instr = instr.split("#", 1)[0].split("//", 1)[0].split(";", 1)[0] # Remove comments
    return(instr.strip())

def decode_instr(instr):
    if re.match(r"^(NOP|HALT)$", instr, re.IGNORECASE):
        return(-1, -1) # Special instructions
    elif match := re.match(r"^(ADD|SUB|AND|OR|XOR|SL|SR|MUL)\s+[Rx]([0-7]),\s*[Rx]([0-7]),\s*[Rx]([0-7])$", instr, re.IGNORECASE):
        aluop = ALUOPS[match.group(1).upper()]
        op_type = R_t
        rd = int(match.group(2))
        rs1 = int(match.group(3))
        rs2 = int(match.group(4))
        misc = 0b00
        binary_encoding = encode_instr(aluop, op_type, misc, rd, rs1, rs2)
    elif match := re.match(r"^(ADDI|SUBI|ANDI|ORI|XORI|SLI|SRI|MULI)\s+[Rx]([0-7]),\s*[Rx]([0-7]),\s*(\d+)$", instr, re.IGNORECASE):
        if (int(match.group(4)) > 31):
            return(-3, -3) # Immediate out of range for I-type
        aluop = ALUOPS[match.group(1).upper()]
        op_type = I_t
        rd = int(match.group(2))
        rs1 = int(match.group(3))
        imm = int(match.group(4))
        misc = (imm & 0b11000) >> 3
        binary_encoding = encode_instr(aluop, op_type, misc, rd, rs1, (imm & 0b111))
    elif match := re.match(r"^(BEQ|BNE|BGT|BLT|BGE|BLE)\s+[Rx]([0-7]),\s*[Rx]([0-7]),\s*(\d+)$", instr, re.IGNORECASE):
        if (int(match.group(4)) > 15):
            return(-3, -3) # Immediate out of range for branch
        aluop = ALUOPS[match.group(1).upper()]
        op_type = BJ_t
        imm = int(match.group(4))
        rs1 = int(match.group(2))
        rs2 = int(match.group(3))
        misc = (imm & 0b1000) >> 2
        binary_encoding = encode_instr(aluop, op_type, misc, (imm & 0b111), rs1, rs2)
    elif match := re.match(r"^JAL\s+[Rx]([0-7]),\s*(\d+)$", instr, re.IGNORECASE):
        if (int(match.group(2)) > 255):
            return(-3, -3) # Immediate out of range for JAL
        rd = int(match.group(1))
        op_type = BJ_t
        imm = int(match.group(2))
        misc = 0b01
        binary_encoding = encode_instr((imm & 0b111), op_type, misc, rd, ((imm & 0b111000) >> 3), 0b000 | ((imm & 0b11000000) >> 6))
    elif match := re.match(r"^(LB|SB)\s+[Rx]([0-7]),\s*(\d+)\(\s*[Rx]([0-7])\s*\)$", instr, re.IGNORECASE):
        if (int(match.group(3)) > 127):
            return(-3, -3) # Immediate out of range for load/store
        aluop = int(match.group(3)) & 0b111
        op_type = LS_t
        imm = int(match.group(3))
        rs1 = int(match.group(4))
        if match.group(1).upper() == 'SB':
            rs2 = int(match.group(2))
            rd = (imm & 0b111000) >> 3
            misc = 0b10 | ((imm & 0b1000000) >> 6)
        else:
            rd = int(match.group(2))
            rs2 = (imm & 0b111000) >> 3
            misc = ((imm & 0b1000000) >> 6)
        binary_encoding = encode_instr(aluop, op_type, misc, rd, rs1, rs2)
    else:
        return(-2, -2) # Invalid instruction

    formatted_bin = format(binary_encoding, '016b')
    return(formatted_bin, bin_to_hex(formatted_bin))

def bin_to_hex(bin_str):
    return(hex(int(bin_str, 2))[2:].upper().zfill(4))

def interpret_true_i(instr, val=0):
    global true_i
    try:
        value = true_i.index(instr+"\n")
        value += 1
    except ValueError:
        value = val
    return(value)

def rem_labels(lines):
    retlines = []
    labels = {}
    keys = []
    values = []

    for i, instr in enumerate(lines):
        label = re.match(r"^(.+):$", instr, re.IGNORECASE)
        if label:
            labels.update({label.group(1): i})
    keys = list(labels.keys())
    keys = [key + ":" for key in keys]
    values = list(labels.values())

    for i, instr in enumerate(lines):
        index = interpret_true_i(instr, -1)
        matchB = re.match(r"^(BEQ|BNE|BGT|BLT|BGE|BLE)\s+[Rx]([0-7]),\s*[Rx]([0-7]),\s*([a-zA-Z0-9_]+)$", instr, re.IGNORECASE)
        labelB = "ArnavSecretStringB" if matchB is None else matchB.group(4)
        matchJ = re.match(r"^JAL\s+[Rx]([0-7]),\s*([a-zA-Z0-9_]+)$", instr, re.IGNORECASE)
        labelJ = "ArnavSecretStringJ" if matchJ is None else matchJ.group(2)
        if not (labelB in instr or labelJ in instr or i in values):
            retlines.append(instr)
        if matchB:
            if (labelB + ":") not in keys:
                print(f"Instruction at line #{index} has undefined label: \"{instr}\"")
                sys.exit(1)
            target_index = labels[labelB]
            offset = target_index - i
            if offset < 0:
                print(f"Instruction at line #{index} has out-of-range label (no backwards branches): \"{instr}\"")
                sys.exit(1)
            if offset > 15:
                print(f"Instruction at line #{index} has out-of-range label: \"{instr}\"")
                sys.exit(1)
            retlines.append(f"{matchB.group(1)} x{matchB.group(2)}, x{matchB.group(3)}, {offset}")
        if matchJ:
            if (labelJ + ":") not in keys:
                print(f"Instruction at line #{index} has undefined label: \"{instr}\"")
                sys.exit(1)
            target_index = labels[labelJ]
            offset = target_index - i
            if offset < 0:
                offset += 256
            if target_index < i:
                offset += 1
            if offset > 255:
                print(f"Instruction at line #{index} has out-of-range label: \"{instr}\"")
                sys.exit(1)
            retlines.append(f"JAL x{matchJ.group(1)}, {offset}")

    return(values, retlines)

def assemble(input, output_binary, output_hex):
    global true_i
    with open("asm/" + input, "r") as file:
        lines = file.readlines()

    cleaned_lines = []
    for i, instr in enumerate(lines):
        true_i.append(instr)
        cleaned_lines.append(strip_and_parse_instr(instr))
    cleaned_lines = [instr for instr in cleaned_lines if instr]
    out_bin = []
    out_hex = []

    j, cleaned_lines = rem_labels(cleaned_lines)

    for i, instr in enumerate(cleaned_lines):
        result_bin, result_hex = decode_instr(instr)
        index = interpret_true_i(instr, -2)
        if (result_hex == -3):
            print(f"Instruction at line #{index} immediate out of range: \"{instr}\"")
            sys.exit(1)
        elif (result_hex == -2):
            print(f"Instruction at line #{index} invalid: \"{instr}\"")
            sys.exit(1)
        elif (result_hex == -1):
            if (instr.upper() == "NOP"):
                out_hex.append("0000")
                out_bin.append("0000000000000000")
            elif (instr.upper() == "HALT"):
                out_hex.append("FFFF")
                out_bin.append("1111111111111111")
        else:
            out_hex.append(result_hex)
            out_bin.append(result_bin)

    with open("binary instr/" + output_binary, "w") as file:
        for line in out_bin:
            file.write(line + "\n")

    with open("hex instr/" + output_hex, "w") as file:
        for line in out_hex:
            file.write(line + "\n")

    return

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(1)

    assemble(sys.argv[1], sys.argv[1].split("_asm.")[0] + "_bin.txt", sys.argv[1].split("_asm.")[0] + "_hex.txt")