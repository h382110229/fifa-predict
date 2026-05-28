# FIFA Predict 定时任务配置脚本
# 以管理员权限运行此脚本

# 任务名称
$taskName = "FIFA_Predict_Odds_Scraper"

# 删除已存在的任务
Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue

# 创建任务触发器（每4小时运行一次）
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Hours 4) -RepetitionDuration (New-TimeSpan -Days 365)

# 创建任务操作
$action = New-ScheduledTaskAction -Execute "D:\AIDev\fifa-predict\run_scraper.bat" -WorkingDirectory "D:\AIDev\fifa-predict"

# 创建任务设置
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RunOnlyIfNetworkAvailable

# 注册任务
Register-ScheduledTask -TaskName $taskName -Trigger $trigger -Action $action -Settings $settings -Description "FIFA Predict 500.com 赔率采集任务"

Write-Host "定时任务已创建: $taskName"
Write-Host "运行频率: 每4小时"
Write-Host "日志文件: D:\AIDev\fifa-predict\logs\scraper.log"

# 显示任务信息
Get-ScheduledTask -TaskName $taskName | Format-List
