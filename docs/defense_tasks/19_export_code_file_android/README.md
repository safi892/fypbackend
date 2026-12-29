# Task 19: Export C++ Code as a Real `.cpp` File on Device (Frontend Only)

**Supervisor might say:**
- "Let the user download/save the documented or optimized C++ code as a `.cpp` file on their phone."

Uses Android's built-in `ActivityResultContracts.CreateDocument` — **no storage permissions required**!

## Files in this folder
| File | Copy to | Action |
|---|---|---|
| `android/ExportCppFileButton.kt` | `codeReviewer/.../ui/components/ExportCppFileButton.kt` | Drop into `DocumentationScreen` or `EditorScreen` |
