Option Explicit
Dim shell
Set shell = CreateObject("WScript.Shell")
MsgBox "VBS execution OK" & vbCrLf & "CWD: " & shell.CurrentDirectory & vbCrLf & "Args: " & WScript.Arguments.Count, vbInformation, "VBS Test"
