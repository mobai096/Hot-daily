"""
Hot Daily Web App — 傻瓜式热点视频生成器
"""
import os, sys, json, threading, time, yaml, uuid
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file

# 把项目根加入路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__)
app.config["SECRET_KEY"] = "hot-daily-local-only"

# 启动时检测 FFmpeg
import subprocess, sys
try:
    subprocess.run(["ffmpeg", "-version"], capture_output=True, timeout=5)
except Exception:
    print("⚠️  未检测到 FFmpeg，视频合成将无法工作")
    print("   安装: apt install ffmpeg / brew install ffmpeg / https://ffmpeg.org")

# 内存状态存储 {task_id: {status, progress, events, videos, error}}
tasks = {}


# ── 首页：配置页 ──
@app.route("/")
def index():
    return render_template("index.html")


# ── 接收配置并开始爬取 ──
@app.route("/api/start", methods=["POST"])
def start():
    data = request.json
    task_id = uuid.uuid4().hex[:12]

    # 保存用户配置到临时文件
    cfg = {
        "llm": {
            "provider": "openai",
            "api_key": data.get("api_key", ""),
            "base_url": data.get("base_url", "https://api.deepseek.com"),
            "model": data.get("model", "deepseek-chat"),
        },
        "media": {
            "pexels_key": data.get("pexels_key", ""),
        },
        "video": {
            "theme": "gold",
            "deco": "underline",
        },
        "user_video_mode": data.get("user_video_mode", False),
    }

    tasks[task_id] = {
        "status": "crawling", "progress": 0, "events": None,
        "videos": [], "error": None, "params": {
            "video_length": data.get("video_length", "medium"),
            "theme": data.get("theme", "gold"),
            "deco": data.get("deco", "shadow"),
            "max_videos": data.get("max_videos", 2),
        },
    }

    # 后台线程执行
    def worker(tid, config):
        try:
            from hot_daily.pipeline import Pipeline
            from hot_daily.crawlers import (
                WeiboCrawler, BaiduCrawler, TouTiaoCrawler,
                BilibiliCrawler, DouyinCrawler, ZhihuCrawler,
            )
            from hot_daily.processor.aggregator import NewsAggregator

            tasks[tid]["progress"] = 10
            tasks[tid]["status"] = "crawling"

            # 爬取
            all_items = []
            for Cls in [WeiboCrawler, BaiduCrawler, TouTiaoCrawler,
                        BilibiliCrawler, DouyinCrawler, ZhihuCrawler]:
                c = Cls()
                all_items.extend(c.fetch_safe())
                c.close()

            tasks[tid]["progress"] = 40

            # 聚类
            agg = NewsAggregator()
            events = agg.aggregate(all_items)
            tasks[tid]["progress"] = 50

            # 保存事件列表（不包含API key的配置）
            event_list = []
            for i, ev in enumerate(events[:20]):
                event_list.append({
                    "id": i,
                    "topic": ev.topic,
                    "sources": ev.sources,
                    "hot_value": ev.hot_value or "",
                    "summary": (ev.summary or "")[:100],
                })

            tasks[tid]["events"] = event_list
            tasks[tid]["config"] = config
            tasks[tid]["pipeline"] = Pipeline(config)
            tasks[tid]["status"] = "select"
            tasks[tid]["progress"] = 60

        except Exception as e:
            tasks[tid]["status"] = "error"
            tasks[tid]["error"] = str(e)

    threading.Thread(target=worker, args=(task_id, cfg), daemon=True).start()
    return jsonify({"task_id": task_id})


# ── 上传视频 ──
UPLOAD_DIR = "cache/user_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.route("/api/upload", methods=["POST"])
def upload_video():
    files = request.files.getlist("videos")
    saved = []
    for f in files:
        if f.filename:
            safe_name = "".join(c for c in f.filename if c.isalnum() or c in ".-_ ")
            path = os.path.join(UPLOAD_DIR, safe_name)
            f.save(path)
            saved.append(path)
    return jsonify({"files": saved})


# ── 轮询状态 ──
@app.route("/api/status/<task_id>")
def get_status(task_id):
    t = tasks.get(task_id)
    if not t:
        return jsonify({"status": "not_found"})
    return jsonify({
        "status": t["status"],
        "progress": t["progress"],
        "events": t["events"],
        "videos": t.get("videos", []),
        "error": t.get("error"),
    })


# ── 用户选择事件组，开始生成 ──
@app.route("/api/generate", methods=["POST"])
def generate():
    data = request.json
    task_id = data.get("task_id")
    selected = data.get("selected", [])  # [event_id1, event_id2]

    t = tasks.get(task_id)
    if not t:
        return jsonify({"error": "task not found"}), 404

    events = t.get("events", [])
    cfg = t.get("config", {})
    pipeline = t.get("pipeline")

    if not pipeline:
        return jsonify({"error": "pipeline not initialized"}), 500

    # 过滤用户选择的事件
    chosen = [e for e in events if e["id"] in selected]
    if not chosen:
        return jsonify({"error": "no event selected"}), 400

    t["status"] = "generating"
    t["progress"] = 70

    def gen_worker(tid, chosen_events, pl, config):
        try:
            videos = []
            total = len(chosen_events)
            from hot_daily.processor.script_gen import ScriptGenerator
            from hot_daily.video.tts import TTSGenerator
            from hot_daily.video.compositor import VideoCompositor
            from hot_daily.media.searcher import MediaSearcher

            # 从任务读取参数
            params = tasks[tid].get("params", {})
            theme = params.get("theme", "gold")
            deco = params.get("deco", "shadow")
            video_len = params.get("video_length", "medium")

            # 初始化 LLM
            llm = None
            if config.get("llm", {}).get("api_key"):
                from openai import OpenAI
                llm_cfg = config["llm"]
                llm = OpenAI(api_key=llm_cfg["api_key"], base_url=llm_cfg.get("base_url", "https://api.deepseek.com"))

            searcher = MediaSearcher(pexels_key=config.get("media", {}).get("pexels_key", ""))
            tts_gen = TTSGenerator()
            comp = VideoCompositor(llm_client=llm)

            for idx, ev_data in enumerate(chosen_events):
                tasks[tid]["progress"] = 70 + int((idx / total) * 25)

                # 构建事件对象
                from hot_daily.models import AggregatedNews
                ev = AggregatedNews(
                    topic=ev_data["topic"],
                    summary=ev_data["summary"],
                    sources=ev_data["sources"],
                    hot_value=ev_data.get("hot_value", ""),
                )

                sg = ScriptGenerator(llm_client=llm)
                script = sg.generate(ev, video_length=video_len)

                # TTS
                sentences = [s.text for s in script.sections
                             if not s.text.startswith("📌") and "关注" not in s.text]
                tts_result = tts_gen.generate_by_sentences(sentences, f"tts_{tid}_{idx}.mp3")

                if not tts_result:
                    continue

                tts_path, durations = tts_result

                # 素材
                media_paths = []
                if config.get("user_video_mode"):
                    # 用户上传的视频
                    import glob
                    user_vids = sorted(glob.glob(os.path.join("cache/user_uploads", "*.mp4")))
                    if user_vids:
                        media_paths = user_vids[:1]
                else:
                    media_paths = searcher.search_videos(ev_data["topic"], count=1)

                # 合成
                safe = "".join(c for c in ev_data["topic"][:20] if c.isalnum()).strip() or "event"
                video = comp.compose(
                    script=script, tts_path=tts_path,
                    subtitle_times=[max(d, 1.0) for d in durations],
                    media_paths=media_paths,
                    output_name=f"{tid}_{idx:02d}_{safe}.mp4",
                    theme=theme, deco=deco,
                )
                if video:
                    videos.append({"title": ev_data["topic"][:40], "path": video})

            tasks[tid]["videos"] = videos
            tasks[tid]["status"] = "done"
            tasks[tid]["progress"] = 100

        except Exception as e:
            import traceback
            tasks[tid]["status"] = "error"
            tasks[tid]["error"] = f"{e}\n{traceback.format_exc()}"

    threading.Thread(target=gen_worker, args=(task_id, chosen, pipeline, cfg), daemon=True).start()
    return jsonify({"task_id": task_id})


# ── 下载视频 ──
@app.route("/api/download/<task_id>/<int:idx>")
def download(task_id, idx):
    t = tasks.get(task_id)
    if not t or idx >= len(t.get("videos", [])):
        return "not found", 404
    video_path = t["videos"][idx]["path"]
    return send_file(video_path, as_attachment=True, download_name=os.path.basename(video_path))


# ── 清理任务 ──
@app.route("/api/clear/<task_id>")
def clear(task_id):
    tasks.pop(task_id, None)
    return jsonify({"ok": True})


def main():
    import webbrowser
    webbrowser.open("http://127.0.0.1:5000")
    print("🔥 Hot Daily Web 已启动: http://127.0.0.1:5000")
    app.run(debug=False, port=5000)


if __name__ == "__main__":
    main()
