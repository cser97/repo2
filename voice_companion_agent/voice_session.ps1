[CmdletBinding()]
param(
    [string]$VoiceName = "Prabhat",
    [string]$FallbackVoice = "Heera",
    [int]$VoiceRate = 0,
    [string]$TargetWindowTitle = "blank_backup"
)

$host.UI.RawUI.WindowTitle = "Antigravity Voice Companion (Win+H Push-to-Talk)"

# Resolve reliable script directory and log file path
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $ScriptDir) { $ScriptDir = $PSScriptRoot }
if (-not $ScriptDir) { $ScriptDir = "C:\Users\sivak\OneDrive\Pictures\blank_backup\AI_Agents\voice_companion_agent" }
$LogFile = Join-Path $ScriptDir "voice_conversation_log.txt"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "     ANTIGRAVITY VOICE COMPANION (WIN+H PUSH-TO-TALK)       " -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " - Voice Input : Windows Voice Typing (Win + H)" -ForegroundColor Gray
Write-Host " - Voice Output: $VoiceName (SAPI/Natural, fallback: $FallbackVoice)" -ForegroundColor Gray
Write-Host " - Target      : $TargetWindowTitle" -ForegroundColor Gray
Write-Host " - Audit Log   : $LogFile" -ForegroundColor Yellow
Write-Host "============================================================`n" -ForegroundColor Cyan

# -------------------------------------------------------------
# 1. Compile Native Keyboard Trigger for Win + H
# -------------------------------------------------------------
$csharp = @"
using System;
using System.Runtime.InteropServices;

public class NativeInput {
    [DllImport("user32.dll")]
    public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, int dwExtraInfo);

    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hWnd);

    [DllImport("user32.dll")]
    public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);

    [DllImport("user32.dll")]
    public static extern bool IsIconic(IntPtr hWnd);

    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();

    [DllImport("user32.dll")]
    public static extern uint GetWindowThreadProcessId(IntPtr hWnd, IntPtr lpdwProcessId);

    [DllImport("user32.dll")]
    public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);

    [DllImport("kernel32.dll")]
    public static extern uint GetCurrentThreadId();

    public const byte VK_LWIN = 0x5B;
    public const byte VK_CONTROL = 0x11;
    public const byte VK_H = 0x48;
    public const byte VK_L = 0x4C;
    public const uint KEYEVENTF_KEYUP = 0x0002;

    public static void ForceForeground(IntPtr hWnd) {
        if (hWnd == IntPtr.Zero) return;
        if (IsIconic(hWnd)) ShowWindow(hWnd, 9); // SW_RESTORE
        IntPtr fg = GetForegroundWindow();
        uint fgThread = GetWindowThreadProcessId(fg, IntPtr.Zero);
        uint curThread = GetCurrentThreadId();
        if (fgThread != curThread) {
            AttachThreadInput(curThread, fgThread, true);
            SetForegroundWindow(hWnd);
            AttachThreadInput(curThread, fgThread, false);
        } else {
            SetForegroundWindow(hWnd);
        }
    }

    public static void TriggerWinH() {
        keybd_event(VK_LWIN, 0, 0, 0);
        keybd_event(VK_H, 0, 0, 0);
        System.Threading.Thread.Sleep(60);
        keybd_event(VK_H, 0, KEYEVENTF_KEYUP, 0);
        keybd_event(VK_LWIN, 0, KEYEVENTF_KEYUP, 0);
    }

    public static void TriggerCtrlL() {
        keybd_event(VK_CONTROL, 0, 0, 0);
        keybd_event(VK_L, 0, 0, 0);
        System.Threading.Thread.Sleep(60);
        keybd_event(VK_L, 0, KEYEVENTF_KEYUP, 0);
        keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0);
    }
}
"@
Add-Type -TypeDefinition $csharp -ErrorAction SilentlyContinue

# -------------------------------------------------------------
# 2. Setup Speech Synthesis (Text-to-Speech Output)
# -------------------------------------------------------------
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type -AssemblyName Microsoft.VisualBasic

$winrtSynth = $null
$asTaskMethod = $null
$sapiSynth = $null
$useSapiPrimary = $false

# Prefer SAPI when a Natural Voice (e.g. Prabhat via NaturalVoiceSAPIAdapter) is registered
try {
    Add-Type -AssemblyName System.Speech
    $sapiSynth = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $sapiSynth.Rate = $VoiceRate
    $sapiMatch = $sapiSynth.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Name -like "*$VoiceName*" } | Select-Object -First 1
    if ($sapiMatch) {
        $sapiSynth.SelectVoice($sapiMatch.VoiceInfo.Name)
        $useSapiPrimary = $true
        Write-Host "[TTS] Selected SAPI Natural Voice: $($sapiMatch.VoiceInfo.Name)" -ForegroundColor Yellow
    }
} catch {}

if (-not $useSapiPrimary) {
    try {
        [Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media, ContentType = WindowsRuntime] | Out-Null
        $winrtSynth = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::new()
        $allVoices = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices
        $selectedVoice = $allVoices | Where-Object { $_.DisplayName -like "*$VoiceName*" } | Select-Object -First 1
        if (-not $selectedVoice) {
            $selectedVoice = $allVoices | Where-Object { $_.DisplayName -like "*$FallbackVoice*" } | Select-Object -First 1
        }
        
        if ($selectedVoice) {
            $winrtSynth.Voice = $selectedVoice
            Write-Host "[TTS] Selected Voice: $($selectedVoice.DisplayName)" -ForegroundColor Yellow
        } else {
            Write-Host "[TTS] Using Default Voice: $($winrtSynth.Voice.DisplayName)" -ForegroundColor Yellow
        }
        
        $asTaskMethod = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
            $_.Name -eq 'AsTask' -and 
            $_.GetParameters().Count -eq 1 -and 
            $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
        } | Select-Object -First 1
    } catch {
        Write-Warning "WinRT synthesizer not available, falling back to SAPI."
        if ($sapiSynth) {
            $match = $sapiSynth.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Name -like "*$FallbackVoice*" } | Select-Object -First 1
            if ($match) { $sapiSynth.SelectVoice($match.VoiceInfo.Name) }
        }
    }
}

function Speak-VoiceMessage([string]$msg) {
    if ([string]::IsNullOrWhiteSpace($msg)) { return }

    if ($useSapiPrimary -and $sapiSynth) {
        $sapiSynth.Speak($msg)
        return
    }
    
    if ($winrtSynth -and $asTaskMethod) {
        try {
            $streamOp = $winrtSynth.SynthesizeTextToStreamAsync($msg)
            $streamTask = $asTaskMethod.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream]).Invoke($null, @($streamOp))
            $streamTask.Wait()
            $stream = $streamTask.Result

            $netStream = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream)
            $player = New-Object System.Media.SoundPlayer($netStream)
            $player.PlaySync()
            $player.Dispose()
            $netStream.Dispose()
            $stream.Dispose()
            return
        } catch {
            Write-Warning "WinRT Playback failed: $_"
        }
    }
    
    if ($sapiSynth) {
        $sapiSynth.Speak($msg)
    }
}

# -------------------------------------------------------------
# 3. Clean Markdown for Speech
# -------------------------------------------------------------
function Clean-Markdown([string]$raw) {
    if ([string]::IsNullOrWhiteSpace($raw)) { return "" }
    $text = $raw
    # Remove code blocks
    $text = [regex]::Replace($text, '(?s)```.*?```', ' ')
    # Remove inline code
    $text = [regex]::Replace($text, '`([^`]+)`', '$1')
    # Remove markdown links [text](url) -> text
    $text = [regex]::Replace($text, '\[([^\]]+)\]\([^\)]+\)', '$1')
    # Remove image tags
    $text = [regex]::Replace($text, '!\[.*?\]\(.*?\)', ' ')
    # Remove headers
    $text = [regex]::Replace($text, '(?m)^#{1,6}\s*', '')
    # Remove bullets
    $text = [regex]::Replace($text, '(?m)^\s*[\*\-\+]\s+', '')
    # Remove bold / italic markers
    $text = [regex]::Replace($text, '(\*\*|\*|__|_)', '')
    # Collapse newlines
    $text = [regex]::Replace($text, '\r?\n+', '. ')
    $text = [regex]::Replace($text, '\s{2,}', ' ')
    return $text.Trim()
}

# -------------------------------------------------------------
# 4. Resolve Active Transcript Log Dynamically
# -------------------------------------------------------------
$baseBrain = "C:\Users\sivak\.gemini\antigravity\brain"

function Get-RecentTranscriptSnapshots() {
    $snapshots = @{}
    $files = Get-ChildItem -Path $baseBrain -Recurse -Filter "transcript.jsonl" -ErrorAction SilentlyContinue |
             Sort-Object LastWriteTime -Descending | Select-Object -First 5
             
    foreach ($f in $files) {
        $highest = -1
        $lines = Get-Content $f.FullName -ErrorAction SilentlyContinue
        if ($lines) {
            for ($i = $lines.Count - 1; $i -ge [Math]::Max(0, $lines.Count - 20); $i--) {
                $line = $lines[$i]
                if ([string]::IsNullOrWhiteSpace($line)) { continue }
                try {
                    $obj = $line | ConvertFrom-Json
                    if ($obj.step_index -gt $highest) {
                        $highest = $obj.step_index
                    }
                } catch {}
            }
        }
        $snapshots[$f.FullName] = $highest
    }
    return $snapshots
}

function Find-NewAgentReply([hashtable]$preSnapshots) {
    $recentFiles = Get-ChildItem -Path $baseBrain -Recurse -Filter "transcript.jsonl" -ErrorAction SilentlyContinue |
                   Sort-Object LastWriteTime -Descending | Select-Object -First 3

    foreach ($f in $recentFiles) {
        $path = $f.FullName
        $startStep = if ($preSnapshots.ContainsKey($path)) { $preSnapshots[$path] } else { -1 }

        $lines = Get-Content $path -ErrorAction SilentlyContinue
        if (-not $lines) { continue }

        for ($i = $lines.Count - 1; $i -ge 0; $i--) {
            $line = $lines[$i]
            if ([string]::IsNullOrWhiteSpace($line)) { continue }
            try {
                $item = $line | ConvertFrom-Json
                # Only return when the response has actual spoken text content (not intermediate tool calls)
                if ($item.step_index -gt $startStep -and 
                    $item.type -eq "PLANNER_RESPONSE" -and 
                    -not [string]::IsNullOrWhiteSpace($item.content) -and 
                    (-not $item.tool_calls -or $item.tool_calls.Count -eq 0)) {
                    $preSnapshots[$path] = $item.step_index
                    return @{ Content = $item.content; Step = $item.step_index }
                }
            } catch {}
        }
    }
    return $null
}

function Wait-ForAgentReply([hashtable]$preSnapshots) {
    $timeoutSec = 600
    $startTime = [DateTime]::Now
    $submitTriggered = $false

    if ($submitRecognizer) {
        try {
            Get-Event -SourceIdentifier "SubmitWord" -ErrorAction SilentlyContinue | Remove-Event
            $submitRecognizer.SetInputToDefaultAudioDevice()
            $submitRecognizer.RecognizeAsync([System.Speech.Recognition.RecognizeMode]::Multiple)
        } catch {}
    }

    try {
        while (([DateTime]::Now - $startTime).TotalSeconds -lt $timeoutSec) {
            Start-Sleep -Milliseconds 350
            Write-Host "." -NoNewline -ForegroundColor DarkYellow

            if ($submitRecognizer -and -not $submitTriggered) {
                $sev = Get-Event -SourceIdentifier "SubmitWord" -ErrorAction SilentlyContinue | Select-Object -First 1
                if ($sev) {
                    Remove-Event -EventIdentifier $sev.EventIdentifier -ErrorAction SilentlyContinue
                    $sRes = $sev.SourceEventArgs.Result
                    if ($sRes -and $sRes.Confidence -ge 0.70) {
                        $sWord = $sRes.Text.ToLowerInvariant()
                        Write-Host "`n[SUBMIT] Heard '$sWord' -> pressing Enter in chat!" -ForegroundColor Cyan
                        Focus-AntigravityWindow -FocusChat $false
                        Start-Sleep -Milliseconds 100
                        $wscript.SendKeys("{ENTER}")
                        $submitTriggered = $true
                        try {
                            $submitRecognizer.RecognizeAsyncCancel()
                            $submitRecognizer.SetInputToNull()
                        } catch {}
                    }
                }
            }

            $found = Find-NewAgentReply -preSnapshots $preSnapshots
            if ($found) {
                Write-Host "`n[REPLY DETECTED] Step $($found.Step)" -ForegroundColor DarkGray
                return $found.Content
            }
        }
        Write-Host ""
        return $null
    } finally {
        if ($submitRecognizer) {
            try {
                $submitRecognizer.RecognizeAsyncCancel()
                $submitRecognizer.SetInputToNull()
            } catch {}
        }
    }
}

function Speak-And-Refocus([string]$replyText) {
    $cleanReply = Clean-Markdown $replyText
    Write-Host "`n[$((Get-Date).ToString('HH:mm:ss'))] AGENT: $cleanReply`n" -ForegroundColor White
    Append-AuditLog "AGENT: $cleanReply"
    Speak-VoiceMessage $cleanReply

    # Automatically refocus back to this console window so user can immediately press Enter!
    try {
        $myTitle = $host.UI.RawUI.WindowTitle
        $wscript.AppActivate($myTitle) | Out-Null
        $proc = Get-Process -Id $PID -ErrorAction SilentlyContinue
        if ($proc -and $proc.MainWindowHandle -ne [IntPtr]::Zero) {
            [NativeInput]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null
        }
    } catch {}
}

function Append-AuditLog([string]$entry) {
    try {
        $timestamp = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
        $formatted = "[$timestamp] $entry`r`n"
        [System.IO.File]::AppendAllText($LogFile, $formatted, [System.Text.Encoding]::UTF8)
    } catch {}
}

function Focus-AntigravityWindow([bool]$FocusChat = $true) {
    $proc = Get-Process -Name "Antigravity IDE" -ErrorAction SilentlyContinue |
            Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero -and $_.MainWindowTitle -like "*$TargetWindowTitle*" } |
            Select-Object -First 1
    if (-not $proc) {
        $proc = Get-Process -Name "Antigravity IDE" -ErrorAction SilentlyContinue |
                Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero } |
                Select-Object -First 1
    }
    if ($proc) {
        [NativeInput]::ForceForeground($proc.MainWindowHandle)
        Start-Sleep -Milliseconds 300
    } else {
        $wscript.AppActivate($TargetWindowTitle) | Out-Null
        Start-Sleep -Milliseconds 350
    }
    if ($FocusChat) {
        [NativeInput]::TriggerCtrlL()
        Start-Sleep -Milliseconds 250
    }
}

$wscript = New-Object -ComObject Wscript.Shell

# Setup optional built-in Windows wake-word listener
$wakeWords = @("start", "talk", "listen", "shuru", "bolo", "begin", "speak", "hello", "cheppu", "vinu", "modalu", "chat")
$wakeRecognizer = $null
try {
    $choices = New-Object System.Speech.Recognition.Choices ($wakeWords + @("exit", "quit"))
    $gb = New-Object System.Speech.Recognition.GrammarBuilder($choices)
    $wakeRecognizer = New-Object System.Speech.Recognition.SpeechRecognitionEngine
    $wakeRecognizer.LoadGrammar((New-Object System.Speech.Recognition.Grammar($gb)))
    Register-ObjectEvent -InputObject $wakeRecognizer -EventName SpeechRecognized -SourceIdentifier "WakeWord" | Out-Null
    Write-Host "[STT] Wake words ready: $($wakeWords -join ', ')" -ForegroundColor Yellow
} catch {
    $wakeRecognizer = $null
}

# Setup optional submit-word listener while dictating ("over", "submit", "anthe")
$submitRecognizer = $null
try {
    $sChoices = New-Object System.Speech.Recognition.Choices @("over", "submit", "anthe", "anthey", "ante")
    $sGb = New-Object System.Speech.Recognition.GrammarBuilder($sChoices)
    $submitRecognizer = New-Object System.Speech.Recognition.SpeechRecognitionEngine
    $submitRecognizer.LoadGrammar((New-Object System.Speech.Recognition.Grammar($sGb)))
    Register-ObjectEvent -InputObject $submitRecognizer -EventName SpeechRecognized -SourceIdentifier "SubmitWord" | Out-Null
    Write-Host "[STT] Submit words ready: over, submit, anthe (or say 'Press Enter')" -ForegroundColor Yellow
} catch {
    $submitRecognizer = $null
}

# Ready greeting
Speak-VoiceMessage "Antigravity voice session ready. Say start or press Enter whenever you want to talk."

# Track highest spoken step across recent conversations (enables follow-up replies while idle)
$liveSnapshots = Get-RecentTranscriptSnapshots

# -------------------------------------------------------------
# 5. Push-to-Talk + Wake-Word Interactive Loop
# -------------------------------------------------------------
try {
    while ($true) {
        Write-Host "------------------------------------------------------------" -ForegroundColor DarkGray
        Write-Host "READY > " -NoNewline -ForegroundColor Green
        Write-Host "Say 'start'/'shuru'/'cheppu'/'vinu' (or [Enter]) to talk ('c' to exit): " -NoNewline -ForegroundColor Yellow

        if ($wakeRecognizer) {
            try {
                Get-Event -SourceIdentifier "WakeWord" -ErrorAction SilentlyContinue | Remove-Event
                $wakeRecognizer.SetInputToDefaultAudioDevice()
                $wakeRecognizer.RecognizeAsync([System.Speech.Recognition.RecognizeMode]::Multiple)
            } catch {}
        }

        $shouldExit = $false
        $shouldFocusChat = $false
        $lastPoll = [DateTime]::Now
        while ($true) {
            if ([Console]::KeyAvailable) {
                $key = [Console]::ReadKey($true)
                if ($key.Key -eq [ConsoleKey]::Enter) {
                    Write-Host ""
                    break
                } elseif ($key.KeyChar -eq 'c' -or $key.KeyChar -eq 'C') {
                    Write-Host "c"
                    $shouldExit = $true
                    break
                }
            }

            if ($wakeRecognizer) {
                $ev = Get-Event -SourceIdentifier "WakeWord" -ErrorAction SilentlyContinue | Select-Object -First 1
                if ($ev) {
                    Remove-Event -EventIdentifier $ev.EventIdentifier -ErrorAction SilentlyContinue
                    $recResult = $ev.SourceEventArgs.Result
                    if ($recResult -and $recResult.Confidence -ge 0.50) {
                        $heard = $recResult.Text.ToLowerInvariant()
                        $conf = [Math]::Round($recResult.Confidence, 2)
                        if ($heard -in @("exit", "quit")) {
                            Write-Host "`n[WAKE] Heard '$heard' ($conf) -> exiting." -ForegroundColor Cyan
                            $shouldExit = $true
                            break
                        } elseif ($heard -in $wakeWords) {
                            $shouldFocusChat = ($heard -eq "chat")
                            Write-Host "`n[WAKE] Heard '$heard' ($conf) -> starting Win+H!" -ForegroundColor Cyan
                            break
                        }
                    }
                }
            }

            if (([DateTime]::Now - $lastPoll).TotalMilliseconds -ge 500) {
                $lastPoll = [DateTime]::Now
                $followUp = Find-NewAgentReply -preSnapshots $liveSnapshots
                if ($followUp) {
                    if ($wakeRecognizer) {
                        try {
                            $wakeRecognizer.RecognizeAsyncCancel()
                            $wakeRecognizer.SetInputToNull()
                        } catch {}
                    }
                    Write-Host "`n[FOLLOW-UP DETECTED] Step $($followUp.Step)" -ForegroundColor DarkGray
                    Speak-And-Refocus $followUp.Content
                    if ($wakeRecognizer) {
                        try {
                            Get-Event -SourceIdentifier "WakeWord" -ErrorAction SilentlyContinue | Remove-Event
                            $wakeRecognizer.SetInputToDefaultAudioDevice()
                            $wakeRecognizer.RecognizeAsync([System.Speech.Recognition.RecognizeMode]::Multiple)
                        } catch {}
                    }
                    Write-Host "------------------------------------------------------------" -ForegroundColor DarkGray
                    Write-Host "READY > " -NoNewline -ForegroundColor Green
                    Write-Host "Say 'start'/'shuru'/'cheppu'/'vinu' (or [Enter]) to talk ('c' to exit): " -NoNewline -ForegroundColor Yellow
                }
            }
            Start-Sleep -Milliseconds 100
        }

        if ($wakeRecognizer) {
            try {
                $wakeRecognizer.RecognizeAsyncCancel()
                $wakeRecognizer.SetInputToNull()
            } catch {}
        }

        if ($shouldExit) {
            Write-Host "`n[EXIT] Ending voice session. Goodbye!" -ForegroundColor Cyan
            Speak-VoiceMessage "Goodbye!"
            break
        }
        
        # Audio cue before activating dictation
        [System.Console]::Beep(1200, 80)
        
        # Refresh snapshot baseline before prompt is submitted
        $liveSnapshots = Get-RecentTranscriptSnapshots
        
        # Bring Antigravity IDE into focus and optionally focus chat box (Ctrl+L)
        Focus-AntigravityWindow -FocusChat $shouldFocusChat
        
        # Trigger native Windows Voice Typing (Win + H)
        [NativeInput]::TriggerWinH()
        
        Write-Host ">>> [VOICE TYPING ACTIVE] Speak into your mic now." -ForegroundColor Cyan
        Write-Host ">>> When finished, say 'anthe' / 'over' / 'submit' / 'Press Enter' (or press [Enter]).`n" -ForegroundColor Green
        
        # Wait for Antigravity's response
        Write-Host "[WAITING] Listening for Antigravity reply" -NoNewline -ForegroundColor Yellow
        $reply = Wait-ForAgentReply -preSnapshots $liveSnapshots
        
        if ($reply) {
            Speak-And-Refocus $reply
        } else {
            Write-Host "`n[TIMEOUT] No response detected within 10 minutes.`n" -ForegroundColor Red
        }
    }
} finally {
    if ($wakeRecognizer) { $wakeRecognizer.Dispose() }
    if ($submitRecognizer) { $submitRecognizer.Dispose() }
    if ($winrtSynth) { $winrtSynth.Dispose() }
    if ($sapiSynth) { $sapiSynth.Dispose() }
}
