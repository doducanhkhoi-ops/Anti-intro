Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
targetId = "default"
extra = ""
If WScript.Arguments.Count >= 1 Then
  targetId = WScript.Arguments(0)
End If
For i = 1 To WScript.Arguments.Count - 1
  a = WScript.Arguments(i)
  If InStr(a, " ") > 0 Then a = """" & a & """"
  extra = extra & " " & a
Next
exe = dir & "\AntigravitySplash.exe"
If fso.FileExists(exe) Then
  cmd = """" & exe & """ """ & targetId & """" & extra
  shell.Run cmd, 1, False
Else
  cmd = "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & dir & "\launch.ps1"" -TargetId """ & targetId & """" & extra
  shell.Run cmd, 0, False
End If
