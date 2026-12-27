
<div align="center">
    <br>
    <img src="readme/icon.png" alt="Fay">
    <h1>FAY</h1>
	<h3>Fay数字人框架</h3>
</div>

！！重要通知：我们已经把Fay的三个版本合并成1个，并致力提供更稳定更全面的功能。

我们致力于思考面向终端的数字人落地应用，并通过完整代码把思考结果呈现给大家。Fay数字人框架，向上适配各种数字人模型技术，向下接入各式大语言模型，并且便于更换诸如TTS、ASR等模型，为单片机、app、网站提供全面的数字人应用接口。      
更新日志：https://qqk9ntwbcit.feishu.cn/wiki/UlbZwfAXgiKSquk52AkcibhHngg
文档：https://qqk9ntwbcit.feishu.cn/wiki/JzMJw7AghiO8eHktMwlcxznenIg


## **功能特点**



- 完全开源，商用免责
- 支持全离线使用
- 全时流式的支持
- 自由匹配数字人模型、大语言模型（openai 兼容接口）、ASR、TTS模型
- 支持数字人自动播报模式（虚拟教师、虚拟主播、新闻播报）
- 支持任意终端使用：单片机、app、网站、大屏、三方业务系统接入等
- 支持多用户多路并发
- 提供文字交互接口、语音交互接口、数字人驱动接口、管理控制接口、自动播报接口、意图接口
- 支持语音指令灵活配置执行（qa.csv）
- 支持自定义知识库、自定义问答对、自定义人设信息
- 支持唤醒及打断对话
- 支持服务器及单机模式
- 支持机器人表情输出
- 支持agent自主决策工具调用
- 基于日程式数字人主动对话
- 支持后台静默启动
- 支持deepseek等thinking llm
- 自我认知提高
- 仿生记忆
- 支持MCP工具管理（sse、studio）
- 提供配置管理中心
- 全链路交互互通

###               

## **Fay数字人框架**

![](readme/chat.png)

![](readme/controller.png)

![](readme/mcp.png)






## **源码启动**


### **环境** 
- Python 3.12

- Windows、macos、ubuntu

- 注：ubuntu需要先安装gcc及portaudio

- ````bash
  sudo apt update
  sudo apt install build-essential
  sudo apt install portaudio19-dev
  ````

  

### **安装依赖**

```shell
pip install -r requirements.txt
```


### **快速启动**
本地
```shell
python main.py start -config_center d19f7b0a-2b8a-4503-8c0d-1a587b90eb69  #使用公共资源，速度非常慢，建议更换成自己的key
```
镜像
```shell
https://www.compshare.cn/images/compshareImage-1cft3sk9gvta?ytag=GPU_fay
```

### **个性化配置**
+ 根目录system.conf.bak 重命名为system.conf，并配置里面的内容

### **本地语音（非必须）**
识别用 SenseVoice 并用 Silero 按人声断句（CPU 即可），合成用 Kokoro（建议有 NVIDIA 显卡，只用 CPU 时一句约需 3 秒），都直接在 Fay 里运行，不联网、不需要 key，也不用另外启动服务。两个可以只用一个。
```shell
#Windows 有 NVIDIA 显卡、且要用 kokoro 时，先把 torch 换成显卡版（没有显卡或不用 kokoro 可跳过这两行）
pip uninstall -y torch
pip install torch --index-url https://download.pytorch.org/whl/cu126
pip install -r requirements-local-voice.txt
python scripts/download_voice_models.py
```
然后在 system.conf 里设置 `asr_mode = sensevoice_local`、`tts_module = kokoro`，重启 Fay，再到管理页面选择声音。

### **管理页面**
+ 浏览器访问 http://127.0.0.1:5000

## **高级玩法**

![](readme/interface.png)



### ***使用数字人（非必须）***
https://qqk9ntwbcit.feishu.cn/wiki/GHevwqxwfiX4hCk8yJCcoJ54nqg




### ***集成到自家产品（非必须）***
https://qqk9ntwbcit.feishu.cn/wiki/Mcw3wbA3RiNZzwkexz6cnKCsnhh



### **联系**

**交流群及资料教程**关注公众号 **fay数字人**（**请先star本仓库**）


**商务联系**

qq467665317


## **致谢**

感谢以下开源项目为 Fay 提供的技术支持：

- [openclaw](https://github.com/openclaw/openclaw) - 提供记忆机制及skills设计的参考
- [OpenAI Codex](https://github.com/openai/codex) - 提供稳定的工具调用能力的参考
- [FunASR](https://github.com/modelscope/FunASR) - 提供语音识别（ASR）能力
- [SenseVoice](https://github.com/FunAudioLLM/SenseVoice) 与 [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) - 提供本地语音识别能力
- [Silero VAD](https://github.com/snakers4/silero-vad) - 提供人声检测能力
- [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh) - 提供本地语音合成能力
