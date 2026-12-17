# PhoneStand 软件复刻原型

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/Q0V82CLC7G)
[![Liberapay](https://img.shields.io/badge/Liberapay-Donate-F6C915?logo=liberapay&logoColor=black)](https://liberapay.com/GHOST_AKU/)

这是对 [utsavm9/PhoneStand](https://github.com/utsavm9/PhoneStand) 最终演示软件链路的本地复刻，保留原项目的核心行为：

```text
ESP32-CAM /capture
        ↓ JPEG 单帧
Python + MTCNN
        ↓ 人脸中心相对画面中心的水平偏差
串口发送 L / R / N
        ↓
Arduino 步进电机控制器
```

它不是浏览器应用，也不依赖手机 App。`process.py` 是软件入口；实际硬件接入时只需要替换摄像头 URL 和 Windows 串口号。

## 目录

```text
phone-stand-replica/
├─ process.py                 # 与原项目同名的运行入口
├─ phone_stand/
│  ├─ controller.py            # 偏差 → L/R/N 的核心判定
│  ├─ detector.py              # facenet-pytorch MTCNN 封装
│  ├─ frame_source.py          # ESP32 /capture 或本地图片输入
│  ├─ render.py                # 调试窗口绘制
│  └─ serial_sink.py           # 串口输出 / dry-run
├─ arduino/serialInput/
│  └─ serialInput.ino          # 原项目的 Arduino 接收端参考
├─ tests/test_controller.py    # 不依赖摄像头/串口的核心测试
├─ requirements.txt
└─ .env.example
```

## Windows 安装

建议使用 Python 3.10 或 3.11；`facenet-pytorch` 会带来 PyTorch 依赖，首次安装可能较慢。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

运行核心软件：

```powershell
.\.venv\Scripts\python.exe process.py `
  --url http://192.168.1.50/capture `
  --serial-port COM5
```

如果只想验证视觉和方向输出，不接 Arduino：

```powershell
.\.venv\Scripts\python.exe process.py `
  --url http://192.168.1.50/capture `
  --dry-run
```

`--dry-run` 仍然需要 ESP32-CAM；没有摄像头时可以对本地图片反复检测：

```powershell
.\.venv\Scripts\python.exe process.py `
  --image .\sample.jpg `
  --dry-run `
  --headless `
  --max-frames 1
```

按 `q` 退出调试窗口。无论是否检测到人脸，都不会停止循环；检测不到人脸时稳定发送 `N`。

## 参数与原项目的对应关系

| 参数 | 默认值 | 作用 |
| --- | --- | --- |
| `--url` | `PHONE_STAND_CAMERA_URL` 或 `http://172.20.10.3/capture` | ESP32-CAM 单帧地址 |
| `--serial-port` | `PHONE_STAND_SERIAL_PORT` | Windows 使用 `COM5` 这类端口 |
| `--baudrate` | `9600` | 与 Arduino `Serial.begin(9600)` 一致 |
| `--threshold` | `0.20` | 人脸中心偏离画面中心超过 20% 才转动 |
| `--max-size` | `500` | 将输入缩放到最长边不超过该值 |
| `--dry-run` | 关闭 | 不打开串口，只打印将发送的字节 |
| `--headless` | 关闭 | 不创建 OpenCV 调试窗口 |
| `--image` | 无 | 用本地图片替代 ESP32-CAM |
| `--max-frames` | 无限 | 便于本地 smoke test |

原始项目在 macOS 上把摄像头和串口写死为 `172.20.10.3` 与 `/dev/cu.usbmodem2401`；本复刻改为命令行参数/环境变量，以便在 Windows 上使用，但控制判定仍然是同一个 20% 阈值的 `L/R/N` 逻辑。

## 串口协议

Python 每帧直接写入一个 ASCII 字节：

```text
L  向左
R  向右
N  不动作
```

没有换行，这是为了与原 Arduino 接收端逐字节读取的方式一致。后续如果要升级到目标角度或 BLE，只需要新增一个 `CommandSink`，不必改人脸判定。

## 测试

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 许可证 / License

本仓库中 GHOST-AKU 有权授权的原创软件代码采用 [BSD Zero Clause License (0BSD)](LICENSE)。该许可不适用于第三方代码或素材，包括 `arduino/serialInput/serialInput.ino` 中来自上游 PhoneStand 的参考代码，以及其他可能来自上游的受版权保护内容。上游未声明开源许可证；这些内容的使用和再分发须另行取得必要授权。第三方依赖遵循各自许可证。

The 0BSD license applies only to original software contributions that GHOST-AKU has the right to license. Third-party material, including the upstream Arduino reference code and any other copyrighted upstream material, is excluded. No permission to redistribute such material is granted by this repository's license.
