# Ad Video Workflow

**用镜头清单生成竖屏广告剪辑**　/　Python 3.10+ · FFmpeg · JSON

将重复剪辑步骤从单次工程中拆出来。每个镜头只需指定文件、起点、时长和推近幅度，脚本统一处理居中裁切、帧率、拼接、混音和成片时长检查。

![六秒测试片的三个输出关键帧](docs/frames.png)

[下载六秒演示 MP4](docs/demo.mp4) · [查看镜头清单](example.json) · [交付检查表](docs/checklist.md)

这是从实际广告制作流程整理出的公开剪辑模块。示例只使用 FFmpeg 生成的测试图案，不含商业素材、企业文档或外部生成服务。选镜与配音由制作者准备，脚本不自动生成创意。

## 安装与复现

安装 Python 3.10 或更新版本和带 libx264 的 FFmpeg，确保 ffmpeg、ffprobe 都在 PATH 中。无需 pip 包。

~~~powershell
git clone https://github.com/808bz/ad-video-workflow.git
cd ad-video-workflow
ffmpeg -version
ffprobe -version
python build_video.py --demo -o output/demo.mp4
~~~

演示用三个两秒的合成镜头生成 360×640、30 fps 的静音预览。上图是从实际输出截取的画面。

## 制作自己的版本

复制 example.json，使用相对清单所在目录的文件路径。将有权使用的素材放在 clips/，根据原片调整时间。

| 字段 | 含义 |
| --- | --- |
| shots | 按播放顺序排列的镜头 |
| file | 本地视频文件 |
| start / duration | 入点和持续时间，单位为秒 |
| zoom | 推近幅度，0 表示不推近，最大 0.25 |
| voice / music | 可选旁白与配乐，不需要的字段可删除 |

~~~powershell
python build_video.py example.json -o output/spot-01.mp4
~~~

正式输出为 1080×1920、30 fps、H.264。原镜头音轨静音，配乐按需循环，旁白超出画面时冻结末帧，避免直接截断最后一句。已有输出不会被覆盖，重复运行请改文件名。

## 边界

居中裁切可能截掉边缘主体。批量输出后需要人工检查构图、旁白、平台规格和使用授权。脚本检查时长，无法判断广告内容是否合规。
