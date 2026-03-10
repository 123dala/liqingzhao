$ErrorActionPreference = 'Stop'

$doc1 = 'C:/liqingzhao/AI多模态桌宠操作说明书V1.0.docx'
$tmpRoot = 'C:/liqingzhao/tmp/docs'
$tmpOut = Join-Path $tmpRoot 'doc1_out_placeholder'
$outDir = 'C:/liqingzhao/output/doc'
$outDoc = Join-Path $outDir '多模态智能体系统V1.0_软著说明书_占位.docx'

New-Item -ItemType Directory -Force -Path $tmpRoot | Out-Null
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

# Extract DOCX
if (Test-Path $tmpOut) { Remove-Item -Recurse -Force $tmpOut }
New-Item -ItemType Directory -Force -Path $tmpOut | Out-Null

Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::ExtractToDirectory($doc1, $tmpOut)

function Load-DocXml($path) {
  $raw = Get-Content -LiteralPath $path -Raw -Encoding Byte
  $utf8 = New-Object System.Text.UTF8Encoding($false,$false)
  $text = $utf8.GetString($raw)
  $settings = New-Object System.Xml.XmlReaderSettings
  $settings.CheckCharacters = $false
  $settings.DtdProcessing = [System.Xml.DtdProcessing]::Prohibit
  $sr = New-Object System.IO.StringReader($text)
  $reader = [System.Xml.XmlReader]::Create($sr, $settings)
  $xml = New-Object System.Xml.XmlDocument
  $xml.Load($reader)
  $reader.Close(); $sr.Close()
  return $xml
}

$doc1XmlPath = Join-Path $tmpOut 'word/document.xml'
$doc1RelsPath = Join-Path $tmpOut 'word/_rels/document.xml.rels'
$doc1Xml = Load-DocXml $doc1XmlPath
[xml]$doc1Rels = Get-Content -LiteralPath $doc1RelsPath -Raw

$wNs = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

function Get-ParagraphText($p) {
  $texts = $p.SelectNodes('.//*[local-name()="t"]') | ForEach-Object { $_.'#text' }
  return ($texts -join '')
}

function Get-ParagraphByTextLargestFont($xml, $text) {
  $paras = $xml.SelectNodes('//*[local-name()="body"]//*[local-name()="p"]')
  $candidates = @()
  foreach ($p in $paras) {
    $line = Get-ParagraphText $p
    if ($line -like "*$text*") {
      $szNode = $p.SelectSingleNode('.//*[local-name()="rPr"]/*[local-name()="sz"]')
      $sz = 0
      if ($szNode -ne $null) {
        $val = $szNode.GetAttribute('val', $wNs)
        if (-not $val) { $val = $szNode.GetAttribute('w:val') }
        if ($val) { $sz = [int]$val }
      }
      $candidates += [pscustomobject]@{P=$p; Size=$sz}
    }
  }
  if ($candidates.Count -eq 0) { return $null }
  return ($candidates | Sort-Object Size -Descending | Select-Object -First 1).P
}

function Get-ParagraphByTextFirst($xml, $text) {
  $paras = $xml.SelectNodes('//*[local-name()="body"]//*[local-name()="p"]')
  foreach ($p in $paras) {
    $line = Get-ParagraphText $p
    if ($line -like "*$text*") { return $p }
  }
  return $null
}

function New-ParagraphFromTemplate($templateP, $text, $docXml) {
  $p = $templateP.CloneNode($true)
  foreach ($child in @($p.ChildNodes)) {
    if ($child.LocalName -ne 'pPr') {
      $null = $p.RemoveChild($child)
    }
  }
  $r = $docXml.CreateElement('w','r',$wNs)
  $templateRun = $templateP.SelectSingleNode('./*[local-name()="r"]')
  if ($templateRun -ne $null) {
    $rPr = $templateRun.SelectSingleNode('./*[local-name()="rPr"]')
    if ($rPr -ne $null) {
      $r.AppendChild($rPr.CloneNode($true)) | Out-Null
    }
  }
  $t = $docXml.CreateElement('w','t',$wNs)
  if ($text -match '^\s|\s$') { $null = $t.SetAttribute('xml:space','preserve') }
  $t.InnerText = $text
  $r.AppendChild($t) | Out-Null
  $p.AppendChild($r) | Out-Null
  return $p
}

function New-EmptyParagraph($docXml) {
  return $docXml.CreateElement('w','p',$wNs)
}

function New-PageBreakParagraph($docXml) {
  $p = $docXml.CreateElement('w','p',$wNs)
  $r = $docXml.CreateElement('w','r',$wNs)
  $br = $docXml.CreateElement('w','br',$wNs)
  $null = $br.SetAttribute('type', $wNs, 'page')
  $r.AppendChild($br) | Out-Null
  $p.AppendChild($r) | Out-Null
  return $p
}

# Templates from doc1
$titleTemplate = Get-ParagraphByTextLargestFont $doc1Xml '用户操作说明书'
if (-not $titleTemplate) { $titleTemplate = Get-ParagraphByTextLargestFont $doc1Xml '多模态智能体系统' }
$coverInfoTemplate = Get-ParagraphByTextFirst $doc1Xml '软件版本：V1.0'
$heading1Template = Get-ParagraphByTextLargestFont $doc1Xml '1. 软件概述'
$heading2Template = Get-ParagraphByTextLargestFont $doc1Xml '2.1 硬件环境要求'
$bodyTemplate = Get-ParagraphByTextFirst $doc1Xml '本软件全称为'
if (-not $bodyTemplate) { $bodyTemplate = Get-ParagraphByTextFirst $doc1Xml '软件采用' }

if (-not $titleTemplate -or -not $coverInfoTemplate -or -not $heading1Template -or -not $heading2Template -or -not $bodyTemplate) {
  throw '未能找到所需的模板段落，请检查原始文档内容。'
}

function AddPara($body, $text) {
  $body.AppendChild((New-ParagraphFromTemplate $bodyTemplate $text $doc1Xml)) | Out-Null
}

function AddH1($body, $text) {
  $body.AppendChild((New-ParagraphFromTemplate $heading1Template $text $doc1Xml)) | Out-Null
}

function AddH2($body, $text) {
  $body.AppendChild((New-ParagraphFromTemplate $heading2Template $text $doc1Xml)) | Out-Null
}

function AddPlaceholder($body, $label) {
  AddPara $body "【插图：$label（此处粘贴截图）】"
}

# Rebuild document body
$body = $doc1Xml.SelectSingleNode('//*[local-name()="body"]')
$sectPr = $body.SelectSingleNode('./*[local-name()="sectPr"]')
$sectPrClone = $sectPr.CloneNode($true)
$body.RemoveAll()

# Cover page
$titleText = '多模态智能体系统 V1.0 版 说明书'
$body.AppendChild((New-ParagraphFromTemplate $titleTemplate $titleText $doc1Xml)) | Out-Null
$body.AppendChild((New-EmptyParagraph $doc1Xml)) | Out-Null
$body.AppendChild((New-EmptyParagraph $doc1Xml)) | Out-Null
$body.AppendChild((New-EmptyParagraph $doc1Xml)) | Out-Null

$coverInfos = @(
  '软件版本：V1.0',
  '著作权人：陈哲宇 章孜耘',
  '编写日期：2026年1月',
  '文档密级：公开',
  '材料类型：软著登记鉴别材料（文档）'
)
foreach ($line in $coverInfos) {
  $body.AppendChild((New-ParagraphFromTemplate $coverInfoTemplate $line $doc1Xml)) | Out-Null
}

$body.AppendChild((New-PageBreakParagraph $doc1Xml)) | Out-Null

AddH1 $body '正文内容（文档鉴别材料）'
AddPara $body '说明：本文件用于软件著作权登记的文档鉴别材料部分，与程序鉴别材料配套提交。'

# Section 1
AddH1 $body '1. 软件概述 / 引言'
AddH2 $body '1.1 开发背景与目的'
AddPara $body '本软件面向桌面端智能陪伴场景，目标是将传统文化与现代人工智能技术融合，提供跨越时空的历史人物陪伴与互动体验。'
AddPara $body '软件强调自然交互、情感陪伴和文化内容传播，提升用户在学习、工作、休闲场景中的互动体验。'

AddH2 $body '1.2 功能简介'
AddPara $body '软件以桌面精灵形式运行，支持文字、语音、图片的多模态对话，并可通过实时视频通话进行沉浸式交流。'
AddPara $body '提供角色选择与切换、多会话管理、主动气泡、睡前伴读、诗歌盲盒、AI占卜、贺词定制等特色功能，并支持语音识别与语音播报。'

AddH2 $body '1.3 运行环境'
$envLines = @(
  '操作系统：Windows 10（64位，版本1903及以上）或 Windows 11（64位），macOS 12及以上可运行核心功能。',
  '处理器：Intel Core i5-8400 或 AMD Ryzen 5 2600 及以上。',
  '内存：8GB及以上，推荐16GB。',
  '存储：安装包约200MB，首次运行需下载约1.5GB语音识别模型，建议预留至少2GB可用空间。',
  '显卡：支持OpenGL 3.3及以上。',
  '音频设备：支持麦克风输入，建议具备降噪能力。',
  '摄像头：视频通话功能需要摄像头，建议720P及以上。',
  '网络：大模型与语音合成服务需要稳定互联网连接。'
)
foreach ($line in $envLines) { AddPara $body $line }

AddH2 $body '1.4 适用对象与场景'
AddPara $body '适用于文化学习、写作灵感、情感陪伴与日常沟通等场景，可面向学生、创作者与泛文化兴趣用户。'
AddPara $body '支持个人桌面使用，亦可用于展示体验与教育辅助场景。'

# Section 2
AddH1 $body '2. 软件总体结构与功能模块'
AddH2 $body '2.1 总体结构'
AddPara $body '系统由桌面客户端、语音能力组件、视觉理解组件与云端大模型服务组成，客户端负责界面展示与输入采集。'
AddPara $body '语音识别与语音合成支持本地模型与云端服务协同，保证可用性与实时性。'

AddH2 $body '2.2 功能模块列表'
AddPara $body '主要模块包括：角色选择与主界面、文字聊天、语音识别交互、语音合成播报、图像理解、视频通话、多会话管理、主动气泡、睡前伴读、诗歌盲盒、AI占卜、贺词定制、设置与密钥管理。'

AddH2 $body '2.3 数据与存储'
AddPara $body '对话记录按会话维度进行本地持久化存储，采用JSON结构保存内容、时间戳与角色信息。'
AddPara $body '模型缓存与多媒体资源独立保存，确保对话数据与资源文件互不影响。'

# Section 3
AddH1 $body '3. 主要功能模块说明（总-分）'

$modules = @(
  @{ Title = '3.1 角色选择与主界面'; Purpose='用于选择历史人物角色并进入主聊天界面，初始化角色人设与主题。'; Steps='打开软件后进入角色选择界面，浏览角色立绘并单击选中角色，确认后进入主聊天界面。'; Placeholder='角色选择界面与主界面截图' },
  @{ Title = '3.2 文字聊天交互'; Purpose='用于与选定角色进行文字对话，支持多轮上下文连续交流。'; Steps='在主聊天界面输入文字并发送，系统生成回复并显示在对话区域。'; Placeholder='文字聊天界面截图' },
  @{ Title = '3.3 语音识别交互（ASR）'; Purpose='将用户语音转写为文字并触发对话，提升自然交互体验。'; Steps='点击麦克风开始录音，说完后自动识别转为文字并生成回复。'; Placeholder='语音识别录音与识别结果截图' },
  @{ Title = '3.4 语音合成播报（TTS）'; Purpose='将AI回复转为语音播报，支持流式播放。'; Steps='开启自动播报选项后，系统在回复生成时同步播放语音。'; Placeholder='语音播报开关与播放状态截图' },
  @{ Title = '3.5 图像多模态理解'; Purpose='支持上传图片并进行视觉理解与回答。'; Steps='点击图片按钮选择本地图片上传，系统完成分析并返回结果。'; Placeholder='图片上传与识别结果截图' },
  @{ Title = '3.6 实时视频通话'; Purpose='结合摄像头图像与语音输入进行多模态对话。'; Steps='点击视频通话按钮进入模式，麦克风与摄像头启用后进行交流。'; Placeholder='视频通话界面截图' },
  @{ Title = '3.7 多会话管理'; Purpose='支持多段独立对话记录，便于切换与追踪。'; Steps='在侧边栏创建新会话或切换历史会话，系统加载对应记录。'; Placeholder='会话列表与切换界面截图' },
  @{ Title = '3.8 主动气泡系统'; Purpose='桌宠空闲时主动展示话题气泡，点击可触发新对话。'; Steps='桌面气泡出现后点击气泡，系统自动开启新的对话话题。'; Placeholder='桌面气泡与触发对话截图' },
  @{ Title = '3.9 睡前伴读模式'; Purpose='提供安眠伴读与诗词朗读，适用于放松和睡前陪伴。'; Steps='在功能区选择睡前伴读，进入朗读界面并开始播放。'; Placeholder='睡前伴读界面截图' },
  @{ Title = '3.10 诗歌盲盒'; Purpose='根据场景生成随机诗词或情诗，提供盲盒式体验。'; Steps='选择盲盒类型并提交，系统生成并展示盲盒结果。'; Placeholder='盲盒配置与结果展示截图' },
  @{ Title = '3.11 AI占卜运势'; Purpose='根据用户信息生成运势卜签与解读结果。'; Steps='填写必要信息并提交，系统生成卜签结果展示。'; Placeholder='占卜配置与结果展示截图' },
  @{ Title = '3.12 贺词定制'; Purpose='为婚礼、生日、开业等场景生成专属贺词。'; Steps='选择场景并填写关键要素，系统生成贺词结果。'; Placeholder='贺词定制配置与结果截图' },
  @{ Title = '3.13 设置与密钥管理'; Purpose='用于配置模型服务密钥、偏好与语音参数。'; Steps='进入设置面板，填写API密钥并保存生效。'; Placeholder='设置面板与密钥配置截图' }
)

foreach ($m in $modules) {
  AddH2 $body $m.Title
  AddPara $body ("功能说明：" + $m.Purpose)
  AddPara $body ("操作流程：" + $m.Steps)
  AddPara $body '输入与输出：输入为用户操作或多媒体数据，输出为文字回复、语音播报或界面结果。'
  AddPara $body '操作要点：保持网络稳定，必要时检查权限（麦克风/摄像头/文件访问）。'
  AddPlaceholder $body $m.Placeholder
}

# Section 4
AddH1 $body '4. 软件使用详细说明（图文并茂）'
$steps = @(
  @{ Text = '第一步：启动软件进入角色选择界面，选择目标角色。'; Label = '角色选择界面' },
  @{ Text = '第二步：进入主聊天页面，查看菜单栏与功能区。'; Label = '主聊天页面' },
  @{ Text = '第三步：在主聊天页面进行文字输入并发送消息。'; Label = '文字聊天操作' },
  @{ Text = '第四步：点击麦克风进行语音录入，等待识别结果。'; Label = '语音识别操作' },
  @{ Text = '第五步：点击图片按钮上传图片进行多模态对话。'; Label = '图片上传操作' },
  @{ Text = '第六步：点击视频通话按钮开启或关闭视频通话。'; Label = '视频通话操作' },
  @{ Text = '第七步：切换侧边栏会话记录查看历史对话。'; Label = '多会话管理' },
  @{ Text = '第八步：进入睡前伴读功能并开始播放。'; Label = '睡前伴读' },
  @{ Text = '第九步：进入盲盒配置并生成盲盒结果。'; Label = '诗歌盲盒' },
  @{ Text = '第十步：进入占卜配置并查看卜签结果。'; Label = 'AI占卜' },
  @{ Text = '第十一步：进入贺词定制并生成结果。'; Label = '贺词定制' },
  @{ Text = '第十二步：打开设置面板配置API密钥与偏好。'; Label = '设置与密钥' }
)

foreach ($s in $steps) {
  AddPara $body $s.Text
  AddPlaceholder $body $s.Label
}

# Section 5
AddH1 $body '5. 数据管理与安全说明'
AddPara $body '对话数据采用本地持久化方式存储，按会话分目录保存，便于管理与检索。'
AddPara $body '涉及API密钥的配置文件采用本地保存方式，用户可通过设置面板管理与更新。'
AddPara $body '软件不主动上传本地文件，上传图片仅用于当前对话处理。'

# Section 6
AddH1 $body '6. 技术特点说明'
$techLines = @(
  '采用PySide6构建无边框透明桌面精灵界面，支持拖拽移动和边缘吸附。',
  '多线程异步架构，音频录制、网络请求、界面渲染分离执行，保证流畅体验。',
  '集成本地语音识别模型（FunASR/SenseVoiceSmall）与VAD语音端点检测，提升识别准确率。',
  '支持流式TTS语音合成，边生成边播报，降低延迟。',
  '支持图片理解与视频通话等多模态能力，提升沉浸感。',
  '多会话管理与本地JSON持久化存储，保证数据隔离与隐私。'
)
foreach ($line in $techLines) { AddPara $body $line }

# Section 7
AddH1 $body '7. 版本信息'
AddPara $body 'V1.0（2026年3月）：首次发布，包含角色选择、多模态对话、语音能力与特色功能模块。'

# Summary
AddH1 $body '总结'
AddPara $body '本说明书按照软著鉴别材料规范，对软件的背景、功能模块、操作流程和技术特点进行了结构化说明，并预留了截图位置，便于后续插入真实界面截图。'

# Append sectPr at end
$body.AppendChild($sectPrClone) | Out-Null

# Save updated XML
$doc1Xml.Save($doc1XmlPath)
$doc1Rels.Save($doc1RelsPath)

# Repack docx
if (Test-Path $outDoc) { Remove-Item -Force $outDoc }
[System.IO.Compression.ZipFile]::CreateFromDirectory($tmpOut, $outDoc)

Write-Output "DONE: $outDoc"
