# How to Run Contract Validation

Run all commands in Windows PowerShell from the contracts folder:

```powershell
cd "c:\Users\rupam\OneDrive\Desktop\BHIV CMO Agent\cmo_intelligence\work\CMO_INTELLIGENCE_OUTPUT_CONTRACTS"
```

---

## 1. Install `jsonschema` (if not already installed)

```powershell
python -m pip install jsonschema
```

---

## 2. Run the Validation Script

```powershell
python validate_examples.py
```

---

## 3. Save Raw Output (with Date and Python Version) to `validation_output.txt`

```powershell
& {
    "Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')"
    "Python: $(python --version 2>&1)"
    ""
    python validate_examples.py 2>&1
} | Tee-Object -FilePath validation_output.txt
```

