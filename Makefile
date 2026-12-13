PYTHON := python
NACAIS := NACAIS.py

TESTS := test test2 test3 test4 test5 test6 test7

OPT ?= $(if $(filter -O% --output-sync%,$(MAKEFLAGS)),1,0)
OPT_FLAG ?= -O

ifeq ($(OPT),1)
    EXPECTED_ASM := Expected-OP
    NACAIS_FLAGS := $(OPT_FLAG)
else
    EXPECTED_ASM := Expected
    NACAIS_FLAGS :=
endif

.PHONY: test test-both clean

test:
	@echo Testing with optimization $(if $(filter 1,$(OPT)),ENABLED,DISABLED)
	@powershell -NoProfile -Command \
		"$$failed = $$false; \
		foreach ($$t in '$(TESTS)'.Split(' ')) { \
			& $(PYTHON) $(NACAIS) \"$${t}_nac.txt\" $(NACAIS_FLAGS) > \"Actual\$${t}_terminal.txt\"; \
			if ($$LASTEXITCODE -ne 0) { \
				Write-Host \"[FAIL] $$t NACAIS Execution\" -ForegroundColor Red; \
				$$failed = $$true; \
				continue; \
			}; \
			$$expected = ([string](Get-Content \"Expected\$${t}_terminal.txt\" -Raw)).TrimEnd(); \
			$$actual = ([string](Get-Content \"Actual\$${t}_terminal.txt\" -Raw)).TrimEnd(); \
			if ($$expected -eq $$actual) \
				{ Write-Host \"[PASS] $$t Terminal Output\" -ForegroundColor Green } \
			else \
				{ Write-Host \"[FAIL] $$t Terminal Output\" -ForegroundColor Red; $$failed = $$true }; \
			if ((Get-FileHash \"$(EXPECTED_ASM)\$${t}_asm.txt\" -ErrorAction Stop).Hash -eq (Get-FileHash \"asm\$${t}_asm.txt\" -ErrorAction Stop).Hash) \
				{ Write-Host \"[PASS] $$t Assembly Output\" -ForegroundColor Green } \
			else \
				{ Write-Host \"[FAIL] $$t Assembly Output\" -ForegroundColor Red; $$failed = $$true }; \
		}; \
		if ($$failed) \
			{ Write-Host ''; Write-Host 'SOME TESTS FAILED' -ForegroundColor Red; exit 1 } \
		else \
			{ Write-Host ''; Write-Host 'ALL TESTS PASSED' -ForegroundColor Blue; exit 0 }"

test-both:
	@$(MAKE) test OPT=0
	@$(MAKE) test OPT=1

clean:
	@powershell -NoProfile -Command "Remove-Item 'Actual\*.txt' -ErrorAction SilentlyContinue"
	@echo Cleaned actual outputs