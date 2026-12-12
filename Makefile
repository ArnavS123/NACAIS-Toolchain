PYTHON := python
NACAIS := NACAIS.py

TESTS := test test2 test3 test4 test5 test6 test7

.PHONY: test clean

test:
	@powershell -NoProfile -Command \
		"$$failed = $$false; \
		foreach ($$t in '$(TESTS)'.Split(' ')) { \
			& $(PYTHON) $(NACAIS) \"$${t}_nac.txt\" > \"Actual\$${t}_terminal.txt\"; \
			$$expected = (Get-Content \"Expected\$${t}_terminal.txt\" -Raw).TrimEnd(); \
			$$actual = (Get-Content \"Actual\$${t}_terminal.txt\" -Raw).TrimEnd(); \
			if ($$expected -eq $$actual) \
				{ Write-Host \"[PASS] $$t Terminal Output\" -ForegroundColor Blue } \
			else \
				{ Write-Host \"[FAIL] $$t Terminal Output\" -ForegroundColor Red; $$failed = $$true }; \
			if ((Get-FileHash \"Expected\$${t}_asm.txt\").Hash -eq (Get-FileHash \"asm\$${t}_asm.txt\").Hash) \
				{ Write-Host \"[PASS] $$t Assembly Output\" -ForegroundColor Blue } \
			else \
				{ Write-Host \"[FAIL] $$t Assembly Output\" -ForegroundColor Red; $$failed = $$true }; \
		}; \
		if ($$failed) \
			{ exit 1 } \
		else \
			{ Write-Host ''; Write-Host 'ALL TESTS PASSED' -ForegroundColor Green }"

clean:
	@powershell -NoProfile -Command "Remove-Item 'Actual\*.txt' -ErrorAction SilentlyContinue"
	@echo Cleaned actual outputs