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
