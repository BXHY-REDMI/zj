# Cinema Cut Engine V2 — 可执行剪辑引擎

这是从 V1 纯文档 SOP 转向真实本地执行的第一阶段。它不是“写了几个 Agent 就算完成”的演示项目，而是可安装、可调用 FFmpeg、能输出视频并进行完整解码质检的执行核心。

## 已实现

- 使用 FFprobe 检查视频文件元数据，递归扫描素材目录。
- 使用 FFmpeg 场景变化分数检测可能的镜头切点（不是语义理解）。
- 读取并校验 JSON 剪辑决策表（EDL）。
- 按时间码裁切、统一画幅/帧率/编码，并真实拼接输出 MP4。
- 可选混合背景音乐，尽可能保留源片段声音。
- 发布渲染音乐版权门禁：唯一曲目记录、CLEARED 状态、授权证据引用、同步权、商业用途、平台、地域、有效期限。
- 导出后重新读取媒体信息，并完整解码所有流进行技术质检。
- 命令行接口，错误使用非零退出码。

## 环境要求

- Python 3.10+
- FFmpeg 与 FFprobe 已安装并加入 PATH
- Python 运行依赖为零

Windows 安装：运行 install_windows.bat。安装后运行 cinema-cut --help。

也可在项目目录执行：
python -m pip install --no-build-isolation .

## 命令

- cinema-cut inspect <视频文件>
- cinema-cut scan <素材目录> --output media-index.json
- cinema-cut scenes <视频文件> --threshold 0.35
- cinema-cut render <EDL.json> <输出.mp4>
- cinema-cut render <EDL.json> <输出.mp4> --release --rights-register rights.json
- cinema-cut qa <输出.mp4>

## EDL 示例

{
  "width": 1920,
  "height": 1080,
  "fps": "25",
  "target_platform": "YouTube",
  "target_territory": "US",
  "commercial_use": true,
  "clips": [
    {"source": "media/shot01.mp4", "in": 1.2, "out": 5.8},
    {"source": "media/shot02.mp4", "in": 0.0, "out": 4.5}
  ],
  "music": {"track_id": "MUSIC-001", "source": "audio/score.wav", "volume": 0.16}
}

相对素材路径以 EDL 文件所在目录为基准。

## 版权安全

发布渲染使用音乐时，必须提供 rights register，且 EDL 必须指定 target_platform 和 target_territory。授权记录必须是 CLEARED，并有证据引用、同步使用权、许可范围和未过期的有效日期。授权范围必须覆盖目标平台和地域。未授权或状态不明时拒绝发布渲染。

系统只验证记录字段和授权范围，不会伪造“法律核验”：它不能独立判断合同真伪、合同法律效力或音乐平台订阅条款。CLEARED 必须由可信的人工审核或可靠的授权核验服务设置。未知状态保持 HOLD。

## 当前能力边界

这一阶段是真实可运行的确定性剪辑执行引擎，不是完整自主电影导演。它可以执行上游人工或 AI 生成的 EDL，但尚未实现：
- 对人物、动作、情绪、剧情因果的多模态语义理解
- 自主判断最佳镜头与电影叙事结构
- 音乐节拍驱动的智能剪辑决策
- Premiere / DaVinci Resolve 原生工程文件生成
- 高级调色、字幕识别生成、视觉特效
- 大模型 Agent 编排、模型路由和长期项目记忆

这些能力不能用静态文档冒充完成。后续必须逐项接入真实模型/工具并建立可复现测试。

## 测试

安装 pytest 后运行：python -m pytest -q

当前回归测试覆盖 EDL 校验、版权状态、授权范围和过期许可。另已用 FFmpeg 生成测试素材，实测多片段拼接、混合有声/无声素材、输出完整解码以及 HOLD 音乐阻止发布渲染。
