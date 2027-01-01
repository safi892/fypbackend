// ============================================================
// FILE: codeReviewer/app/src/main/java/com/secure/codereviewer/ui/screens/welcome/SignupScreen.kt
//
// 1. FIND the existing `var email by remember { mutableStateOf("") }` line and paste BELOW it.
// 2. FIND the Email `OutlinedTextField(...)` block and paste the Roll Number field BELOW it.
// 3. FIND the `register(...)` call and pass `rollNumber` into it.
// ============================================================

// Paste inside SignupScreen.kt:

// 1. State variable near name/email/password:
var rollNumber by remember { mutableStateOf("") }

// 2. TextField right below Email field:
OutlinedTextField(
    value = rollNumber,
    onValueChange = { rollNumber = it },
    label = { Text("Roll Number") },
    singleLine = true,
    modifier = Modifier.fillMaxWidth()
)

// 3. Pass rollNumber.trim().takeIf { it.isNotBlank() } into your register(...) call!
