PYTHON := python
NACAIS := NACAIS.py

TESTS := test test2 test3 test4 test5 test6 test7
TESTS_OPT := redundant_conditionals unreachable_branches constant_arithmetic repeated_expressions score_calculator fibonacci

# OPT=0: no optimization; OPT=1: normal optimization; OPT=2: full optimization.
OPT ?= $(if $(filter -O% --output-sync%,$(MAKEFLAGS)),2,0)

ifeq ($(OPT),0)
    EXPECTED_DIR := Expected
    NACAIS_FLAGS :=
else ifeq ($(OPT),1)
    EXPECTED_DIR := Expected-OP
    NACAIS_FLAGS := -o
else ifeq ($(OPT),2)
    EXPECTED_DIR := Expected-OP-ADV
    NACAIS_FLAGS := -O
else
    $(error Invalid OPT=$(OPT). Use 0, 1, or 2)
endif

.PHONY: test test-all testopt clean

test:
	@echo Testing OPT=$(OPT) against $(EXPECTED_DIR)
	@powershell -NoProfile -Command \
		"$$failed = $$false; \
		foreach ($$t in '$(TESTS)'.Split(' ')) { \
			if ($$t -eq 'realistic') { \
				'3' | & $(PYTHON) $(NACAIS) \"$${t}_nac.txt\" $(NACAIS_FLAGS) > \"Actual\$${t}_terminal.txt\"; \
			} else { \
				& $(PYTHON) $(NACAIS) \"$${t}_nac.txt\" $(NACAIS_FLAGS) > \"Actual\$${t}_terminal.txt\"; \
			}; \
			if ($$LASTEXITCODE -ne 0) { \
				Write-Host \"[FAIL] $$t NACAIS Execution\" -ForegroundColor Red; \
				$$failed = $$true; \
				continue; \
			}; \
			$$expected = ([string](Get-Content \"$(EXPECTED_DIR)\$${t}_terminal.txt\" -Raw)).TrimEnd(); \
			$$actual = ([string](Get-Content \"Actual\$${t}_terminal.txt\" -Raw)).TrimEnd(); \
			if ($$expected -eq $$actual) \
				{ Write-Host \"[PASS] $$t Terminal Output\" -ForegroundColor Green } \
			else \
				{ Write-Host \"[FAIL] $$t Terminal Output\" -ForegroundColor Red; $$failed = $$true }; \
			if ((Get-FileHash \"$(EXPECTED_DIR)\$${t}_asm.txt\" -ErrorAction Stop).Hash -eq (Get-FileHash \"asm\$${t}_asm.txt\" -ErrorAction Stop).Hash) \
				{ Write-Host \"[PASS] $$t Assembly Output\" -ForegroundColor Green } \
			else \
				{ Write-Host \"[FAIL] $$t Assembly Output\" -ForegroundColor Red; $$failed = $$true }; \
		}; \
		if ($$failed) \
			{ Write-Host ''; Write-Host 'SOME TESTS FAILED' -ForegroundColor Red; exit 1 } \
		else \
			{ Write-Host ''; Write-Host 'ALL TESTS PASSED' -ForegroundColor Blue; exit 0 }"

test-all:
	@$(MAKE) test OPT=0
	@$(MAKE) test OPT=1
	@$(MAKE) test OPT=2

testopt:
	@powershell -NoProfile -Command \
		"Write-Host ('{0,-25} {1,8} {2,8} {3,8}' -f 'Test Case', 'OPT-0', 'OPT-1', 'OPT-2'); \
		Write-Host ('-' * 52); \
		foreach ($$t in '$(TESTS_OPT)'.Split(' ')) { \
			$$counts = @(); \
			foreach ($$opt in 0, 1, 2) { \
				$$flags = @(); \
				if ($$opt -eq 1) { $$flags = @('-o') }; \
				if ($$opt -eq 2) { $$flags = @('-O') }; \
				if ($$t -eq 'redundant_conditionals') { \
					'7' | & $(PYTHON) $(NACAIS) \"$${t}_nac.txt\" @flags | Out-Null; \
				} elseif ($$t -eq 'repeated_expressions') { \
					'3', '4' | & $(PYTHON) $(NACAIS) \"$${t}_nac.txt\" @flags | Out-Null; \
				} elseif ($$t -eq 'score_calculator') { \
					'3' | & $(PYTHON) $(NACAIS) \"$${t}_nac.txt\" @flags | Out-Null; \
				} else { \
					& $(PYTHON) $(NACAIS) \"$${t}_nac.txt\" @flags | Out-Null; \
				}; \
				if ($$LASTEXITCODE -ne 0) { \
					Write-Host \"[FAIL] $$t OPT-$$opt\" -ForegroundColor Red; \
					exit 1; \
				}; \
				$$counts += @(Get-Content \"asm\$${t}_asm.txt\" -ErrorAction Stop | Where-Object { \
					$$_.Trim() -ne '' -and $$_ -notmatch ':' \
				}).Count; \
			}; \
			Write-Host ('{0,-25} {1,8} {2,8} {3,8}' -f $$t, $$counts[0], $$counts[1], $$counts[2]); \
		}"

clean:
	@powershell -NoProfile -Command "Remove-Item 'Actual\*.txt' -ErrorAction SilentlyContinue"
	@echo Cleaned actual outputs
