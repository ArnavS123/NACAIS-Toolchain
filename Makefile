PYTHON := python
NACAIS := NACAIS.py

TESTS := test test2 test3 test4 test5 test6 test7 realistic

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

.PHONY: test test-all clean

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

clean:
	@powershell -NoProfile -Command "Remove-Item 'Actual\*.txt' -ErrorAction SilentlyContinue"
	@echo Cleaned actual outputs
