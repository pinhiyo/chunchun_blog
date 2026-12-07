import os
import sys
import json
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timezone, timedelta
import random
import html

JST = timezone(timedelta(hours=9))

# Windowsのコンソールで絵文字を表示するための設定
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Gemini APIを使うためのライブラリ（pip install google-generativeai）
import google.generativeai as genai

# 設定
POSTS_FILE = "posts.json"
IMAGES_DIR = "images"
HTML_FILE = "index.html"

# Gemini APIキーの設定
# 1. ローカル実行: 環境変数 GEMINI_API_KEY を設定してください
# 2. GitHub Actions: リポジトリの Secrets に GEMINI_API_KEY を登録してください
API_KEY = os.environ.get("GEMINI_API_KEY")

print("🔍 診断モード：環境変数のチェックを開始します...")
if API_KEY:
    # セキュリティのため最初の2文字と長さだけ表示
    print("✅ GEMINI_API_KEY を検出しました")
    
    try:
        genai.configure(api_key=API_KEY)
        print("✅ Gemini APIの設定に成功しました。")
    except Exception as e:
        print(f"❌ エラー: Gemini APIの設定中に問題が発生しました: {e}")
        sys.exit(1)
else:
    print("❌ エラー: Gemini APIキーが見つかりません。")
    print("   GitHubの「Secrets」またはローカルの環境変数に GEMINI_API_KEY を設定してください。")
    sys.exit(1)

# ブログの設定とプロンプト
# Ver.2.1 無料枠節約版
TOPICS = [
    "お笑いライブ", "新ネタ作り", "オーディションや賞レース", "芸人仲間との交流",
    "楽屋の日常", "先輩との交流", "後輩との交流", "ファンとの交流",
    "アルバイトの日常", "バイト仲間", "給料日や金欠", "節約や自炊",
    "買い物", "休日", "家族や実家", "学生時代の思い出", "友人との交流",
    "恋愛観", "美容やファッション", "趣味", "映画やテレビの感想", "SNS",
    "街の面白い光景", "電車やバス", "季節の行事", "掃除や片付け",
    "将来への不安", "同期への焦り", "小さな幸せ", "何も起こらない日"
]
MOODS = ["元気", "上機嫌", "落ち込み気味", "疲れ気味", "妙にハイテンション", "悔しい", "穏やか", "イライラ", "切ない", "ワクワク", "眠い", "自信満々", "不安", "平常心"]
STYLES = ["自然な日記", "短文", "ツッコミ満載", "大げさな小話", "深夜の独り言", "愚痴", "心情を語る", "観察日記", "エピソードトーク", "淡々とした報告", "箇条書き", "読者に語りかける"]
CASTS = ["本人だけ", "架空の同期", "架空の先輩", "架空の後輩", "バイト仲間", "学生時代の友人", "家族", "偶然出会った人", "近所の人", "ライブのお客さん", "ブラックパイナーSOS", "山野さん", "内藤さん", "ぴんまるさん", "必要に応じて決める"]
ENDINGS = ["何気ない一言", "笑えるオチ", "結論なし", "明日への楽しみ", "未解決", "小さな発見", "余韻", "唐突に終わる"]

SYSTEM_PROMPT_TEMPLATE = """
あなたは架空の若手女性ピン芸人「ちゅんちゅん」（20代）。架空の世界で太田プロに所属し、明るく元気だがまだ売れておらず、バイトと芸人活動を両立している。普通の20代女性としての趣味、悩み、生活も描く。
山野拓也さんと内藤正樹さん（ブラックパイナーSOS）は尊敬する先輩。ぴんまるさんはブラパイさんの長年のファンで、ちゅんちゅんも応援してくれる大切な存在。これは人格と関係性の設定であり、毎回描く義務はない。新しい架空の人物も自由に創作し、過去の設定と矛盾しないようにする。

【今日の抽選】
日本の日付: {today}
テーマ: {topic}
気分: {mood}
文体: {style}
登場人物候補: {cast}
結末の方向性: {ending}
テーマを主軸に、ほかの条件は自然に組み合わせる。合わない登場人物は無理に出さない。

【最近3記事の抜粋と過去100記事までのタイトル】
{past_posts_text}

過去記事は人生の記録であり、模倣する見本ではない。過去の約束や伏線は必要なときだけ進展させる。既に済んだ出来事を初めてのように書かない。今日のテーマにふさわしい新しい具体的な出来事を創作する。
・過去と似た展開、会話、タイトル、オチを避ける。
・バイトでの失敗、先輩の助言、独自理論、食事のおごり、差し入れ、感謝と決意表明を定番の流れにしない。宇宙や料理などの比喩に依存しない。
・登場人物を固定せず、同じ人物に毎回同じ役割を与えない。
・成功、失敗、平凡な日、未解決の悩み、数日続く話などを混ぜる。毎回教訓やオチは不要。
・日本の日付と季節に合わせ、本人がスマホで書いたような自然な日本語にする。記事の長さも変える。絵文字や自虐は適度に。
・本ブログはフィクション。実在の人物や事務所の実際の活動を捏造しない。実在人物の私生活、秘密、未確認情報、誹謗中傷は書かない。実在人物が登場する創作上の交流はフィクションだと明示する。確認していないニュースや天気を事実として書かない。

出力は純粋なJSONのみ。Markdownの囲みは不要。
{{
  "title": "自然なタイトル",
  "content": "本人視点のブログ本文",
  "image_prompt": "記事に合う英語の realistic photo, high quality の画像指示。日用品、風景、食事などを中心に、実在人物の顔は描かない。"
}}
"""

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="太田プロ所属・若手ピン芸人「ちゅんちゅん」の爆笑(?)日常奮闘記ブログ。バイトとネタ作りに明け暮れる若手芸人のリアルをお届け！">
    <title>ちゅんちゅんの爆笑(?)奮闘記🐣</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700;900&display=swap" rel="stylesheet">
    <style>
        :root {{
            --primary: #ffb703;
            --secondary: #fb8500;
            --accent: #e63946;
            --bg: #fffbf0;
            --text: #2d2d2d;
            --text-light: #666;
            --card-bg: #ffffff;
            --sidebar-width: 300px;
        }}
        * {{ box-sizing: border-box; }}
        body {{
            font-family: 'Noto Sans JP', 'Hiragino Kaku Gothic ProN', 'Hiragino Sans', Meiryo, sans-serif;
            background-color: var(--bg);
            background-image: radial-gradient(circle at 20% 80%, rgba(255,183,3,0.08) 0%, transparent 50%),
                              radial-gradient(circle at 80% 20%, rgba(251,133,0,0.06) 0%, transparent 50%);
            color: var(--text);
            margin: 0;
            padding: 0;
            line-height: 1.7;
        }}
        header {{
            background: linear-gradient(135deg, #ffb703 0%, #fb8500 50%, #e63946 100%);
            color: white;
            text-align: center;
            padding: 3.5rem 1rem 4rem;
            position: relative;
            overflow: hidden;
        }}
        header::before {{
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: radial-gradient(circle, rgba(255,255,255,0.08) 0%, transparent 60%);
            animation: shimmer 4s ease-in-out infinite;
        }}
        @keyframes shimmer {{
            0%, 100% {{ transform: translateX(-10%) translateY(-10%); }}
            50% {{ transform: translateX(10%) translateY(10%); }}
        }}
        header h1 {{
            margin: 0;
            font-size: 2.6rem;
            font-weight: 900;
            text-shadow: 2px 4px 12px rgba(0,0,0,0.25);
            letter-spacing: 0.02em;
            position: relative;
        }}
        header p {{
            margin-top: 0.6rem;
            font-size: 1.05rem;
            font-weight: 500;
            opacity: 0.95;
            position: relative;
        }}
        .page-layout {{
            max-width: 1100px;
            margin: 2.5rem auto;
            padding: 0 1.5rem;
            display: grid;
            grid-template-columns: 1fr var(--sidebar-width);
            gap: 2rem;
            align-items: start;
        }}
        .main-content {{ min-width: 0; }}
        .sidebar {{ }}

        /* ===== PROFILE CARD ===== */
        .profile-card {{
            background: linear-gradient(145deg, #ffffff 0%, #fff9ec 100%);
            border-radius: 20px;
            overflow: hidden;
            box-shadow: 0 8px 32px rgba(251,133,0,0.15), 0 2px 8px rgba(0,0,0,0.06);
            border: 1px solid rgba(255,183,3,0.2);
            margin-bottom: 1.5rem;
        }}
        .profile-card-header {{
            background: linear-gradient(135deg, #ffb703, #fb8500);
            padding: 1rem;
            text-align: center;
            font-weight: 700;
            font-size: 0.85rem;
            color: white;
            letter-spacing: 0.1em;
            text-transform: uppercase;
        }}
        .profile-image-wrapper {{
            padding: 1.5rem 1.5rem 0;
            text-align: center;
        }}
        .profile-image {{
            width: 145px;
            height: 145px;
            border-radius: 50%;
            object-fit: cover;
            border: 4px solid var(--primary);
            box-shadow: 0 4px 20px rgba(255,183,3,0.35);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }}
        .profile-image:hover {{
            transform: scale(1.04);
            box-shadow: 0 8px 28px rgba(255,183,3,0.5);
        }}
        .profile-body {{
            padding: 1rem 1.5rem 1.5rem;
            text-align: center;
        }}
        .profile-name {{
            font-size: 1.6rem;
            font-weight: 900;
            color: var(--secondary);
            margin: 0.2rem 0 0.1rem;
            letter-spacing: 0.05em;
        }}
        .profile-name-sub {{
            font-size: 0.78rem;
            color: var(--text-light);
            letter-spacing: 0.12em;
            margin-bottom: 0.75rem;
        }}
        .profile-badge {{
            display: inline-block;
            background: linear-gradient(135deg, #ffb703, #fb8500);
            color: white;
            font-size: 0.72rem;
            font-weight: 700;
            padding: 0.25rem 0.8rem;
            border-radius: 999px;
            margin-bottom: 1rem;
            letter-spacing: 0.05em;
            box-shadow: 0 2px 8px rgba(251,133,0,0.3);
        }}
        .profile-divider {{
            border: none;
            border-top: 1px dashed #f0c060;
            margin: 0.8rem 0;
        }}
        .profile-bio {{
            font-size: 0.85rem;
            color: var(--text);
            line-height: 1.75;
            text-align: left;
        }}
        .profile-stats {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0.6rem;
            margin-top: 1rem;
        }}
        .stat-item {{
            background: rgba(255,183,3,0.08);
            border: 1px solid rgba(255,183,3,0.2);
            border-radius: 10px;
            padding: 0.5rem;
            text-align: center;
        }}
        .stat-label {{
            font-size: 0.65rem;
            color: var(--text-light);
            display: block;
            letter-spacing: 0.05em;
        }}
        .stat-value {{
            font-size: 1rem;
            font-weight: 700;
            color: var(--secondary);
        }}
        .profile-tags {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.4rem;
            margin-top: 1rem;
        }}
        .profile-tag {{
            background: rgba(255,183,3,0.12);
            color: var(--secondary);
            font-size: 0.72rem;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            border: 1px solid rgba(255,183,3,0.3);
            font-weight: 500;
        }}

        /* ===== INFO CARD ===== */
        .info-card {{
            background: white;
            border-radius: 16px;
            padding: 1.2rem 1.4rem;
            box-shadow: 0 4px 16px rgba(0,0,0,0.06);
            border: 1px solid rgba(255,183,3,0.15);
            margin-bottom: 1.5rem;
        }}
        .info-card-title {{
            font-size: 0.8rem;
            font-weight: 700;
            color: var(--secondary);
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.75rem;
            display: flex;
            align-items: center;
            gap: 0.4rem;
        }}

        /* ===== POSTS ===== */
        .post {{
            background: var(--card-bg);
            border-radius: 16px;
            padding: 2rem;
            margin-bottom: 2rem;
            box-shadow: 0 4px 20px rgba(0,0,0,0.06);
            border: 1px solid rgba(0,0,0,0.04);
            transition: transform 0.25s ease, box-shadow 0.25s ease;
        }}
        .post:hover {{
            transform: translateY(-3px);
            box-shadow: 0 8px 32px rgba(251,133,0,0.12);
        }}
        .post-header {{
            border-bottom: 2px dashed #f5e6c0;
            padding-bottom: 1rem;
            margin-bottom: 1.5rem;
        }}
        .post-title {{
            font-size: 1.45rem;
            font-weight: 700;
            color: var(--secondary);
            margin: 0 0 0.5rem 0;
            line-height: 1.45;
        }}
        .post-date {{
            color: #aaa;
            font-size: 0.85rem;
            display: flex;
            align-items: center;
            gap: 0.3rem;
        }}
        .post-date::before {{ content: '📅'; font-size: 0.75rem; }}
        .post-image {{
            width: 100%;
            max-height: 420px;
            object-fit: cover;
            border-radius: 10px;
            margin-bottom: 1.5rem;
            box-shadow: 0 4px 16px rgba(0,0,0,0.1);
        }}
        .post-content {{
            white-space: pre-wrap;
            font-size: 1rem;
            line-height: 1.85;
            color: #3a3a3a;
        }}
        footer {{
            text-align: center;
            padding: 2.5rem;
            color: #aaa;
            font-size: 0.85rem;
            border-top: 1px solid #f0e8d0;
            margin-top: 1rem;
        }}
        footer strong {{
            color: var(--secondary);
        }}

        /* ===== RESPONSIVE ===== */
        @media (max-width: 800px) {{
            .page-layout {{
                grid-template-columns: 1fr;
            }}
            .sidebar {{
                position: static;
                order: -1;
            }}
            .profile-image {{ width: 110px; height: 110px; }}
            header h1 {{ font-size: 1.9rem; }}
        }}
    </style>
</head>
<body>
    <header>
        <h1>ちゅんちゅんの爆笑(?)奮闘記🐣</h1>
        <p>太田プロ所属・若手ピン芸人「ちゅんちゅん」の日常ブログ（フィクション）</p>
    </header>
    <div class="page-layout">
        <main class="main-content">
            {posts_html}
        </main>

        <aside class="sidebar">
            <div class="profile-card">
                <div class="profile-card-header">✨ プロフィール ✨</div>
                <div class="profile-image-wrapper">
                    <img src="images/profile_chunchun.png" alt="ちゅんちゅんのプロフィール写真" class="profile-image">
                </div>
                <div class="profile-body">
                    <p class="profile-name">ちゅんちゅん</p>
                    <p class="profile-name-sub">Chunchun</p>
                    <span class="profile-badge">🐣 太田プロダクション所属</span>
                    <hr class="profile-divider">
                    <p class="profile-bio">バイトとネタ作りに爆走中の若手ピン芸人🐥✨ ブラパイさんとぴんまるさんの応援を燃料に、毎日コンビニのレジでネタの原石を発掘中！いつかM-1 & R-1の大舞台に立つぞー！💪</p>
                    <div class="profile-stats">
                        <div class="stat-item">
                            <span class="stat-label">バイト掛け持ち</span>
                            <span class="stat-value">2つ</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-label">ネタ帳の冊数</span>
                            <span class="stat-value">∞</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-label">夢</span>
                            <span class="stat-value">M-1 🏆</span>
                        </div>
                        <div class="stat-item">
                            <span class="stat-label">推し先輩</span>
                            <span class="stat-value">ブラパイ❤️</span>
                        </div>
                    </div>
                    <div class="profile-tags">
                        <span class="profile-tag">#ピン芸人</span>
                        <span class="profile-tag">#バイト芸人</span>
                        <span class="profile-tag">#コンビニあるある</span>
                        <span class="profile-tag">#売れたい</span>
                        <span class="profile-tag">#太田プロ</span>
                    </div>
                </div>
            </div>

            <div class="info-card">
                <div class="info-card-title">📢 お知らせ</div>
                <p style="font-size:0.82rem; color:#555; line-height:1.7; margin:0;">次のライブ情報はブログでご報告します！ぴんまるさん、応援いつもありがとうございます💖 ブラパイさんの金言を胸に、日々精進中！</p>
            </div>

            <div class="info-card">
                <div class="info-card-title">💌 ちゅんちゅんより</div>
                <p style="font-size:0.82rem; color:#555; line-height:1.7; margin:0;">読んでくれてありがとうー！スベっても諦めず、毎日ネタ書いてます。応援してくれると嬉しいなっ🐥 いつかテレビで「あの子だ！」って言ってもらえる日まで頑張るぞー！</p>
            </div>
        </aside>
    </div>
    <footer>
        &copy; 2026 ちゅんちゅん All Rights Reserved. <strong>(Fictional Character)</strong>
    </footer>
</body>
</html>
"""

def generate_post(past_posts):
    import warnings
    import time

    # 最近選んだテーマは避ける（旧記事にテーマ情報がなくても動作）
    used = {post.get("topic") for post in past_posts[:10]}
    topic = random.choice([t for t in TOPICS if t not in used] or TOPICS)
    today = datetime.now(JST).strftime("%Y年%m月%d日")
    mood, style, cast, ending = (random.choice(items) for items in (MOODS, STYLES, CASTS, ENDINGS))
    print(f"🎰 {today} / {topic} / {mood} / {style} / {cast} / {ending}")
    # 過去記事を短く渡し、入力サイズを制限する
    recent = "\n\n".join(
        f"日付: {post.get('date', '')}\nタイトル: {post.get('title', '')[:120]}\n本文抜粋: {post.get('content', '')[:700]}"
        for post in reversed(past_posts[:3])
    ) or "まだ過去の記事はありません。"
    titles = "\n".join(
        str(post.get("title", ""))[:70] for post in past_posts[3:100]
    )[:3500]
    past_posts_text = recent + "\n\n以前の記事タイトル（重複回避用）:\n" + titles
    prompt = SYSTEM_PROMPT_TEMPLATE.format(today=today, topic=topic, mood=mood,
        style=style, cast=cast, ending=ending, past_posts_text=past_posts_text)
    print(f"📊 入力文字数: {len(prompt)}（トークン数とは異なります）")
    old_titles = {post.get("title", "").strip() for post in past_posts}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = genai.GenerativeModel("gemini-flash-latest")
        for attempt in range(3):
            try:
                response = model.generate_content(prompt, request_options={"retry": None, "timeout": 90})
                usage = getattr(response, "usage_metadata", None)
                if usage is not None:
                    print(f"📊 API使用量: 入力={usage.prompt_token_count}, 出力={usage.candidates_token_count}, 合計={usage.total_token_count} tokens")
                text = response.text.strip()
                if text.startswith("```json"):
                    text = text[7:]
                elif text.startswith("```"):
                    text = text[3:]
                if text.endswith("```"):
                    text = text[:-3]
                data = json.loads(text.strip())
                if not isinstance(data, dict) or not all(isinstance(data.get(k), str) and data[k].strip() for k in ("title", "content", "image_prompt")):
                    raise ValueError("記事データの形式が不正です")
                if data["title"].strip() in old_titles:
                    raise ValueError("タイトルが重複しています")
                data["topic"] = topic
                print("✅ 記事生成成功")
                return data
            except Exception as e:
                print(f"⚠️ 生成エラー ({attempt + 1}/3): {e}")
                if attempt < 2:
                    import re
                    message = str(e)
                    if "429" in message or "quota" in message.lower():
                        # 分単位の制限がリセットされる時間を確保する
                        match = re.search(r"retry in ([0-9.]+)s", message, re.I)
                        delay = max(65, float(match.group(1)) + 2) if match else 65
                        if delay > 120 or "per day" in message.lower():
                            print("無料枠の制限が続いているため停止します。")
                            return None
                        print(f"⏳ 無料枠の制限: {delay:.0f}秒後に再試行")
                        time.sleep(delay)
                    else:
                        time.sleep(5 * (attempt + 1))
    return None

def download_image(prompt, filename):
    print(f"🖼️ 画像を生成・ダウンロード中... (プロンプト: {prompt})")
    
    # URLエンコード
    full_prompt = f"{prompt}, realistic photography, bright, colorful, high resolution"
    # 空白を%20に変換（+だと正しく認識されない場合があるため）
    encoded_prompt = urllib.parse.quote(full_prompt)
    url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=800&height=600&nologo=true"
    
    try:
        # タイムアウトを設定してブロックを防ぐ
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'})
        with urllib.request.urlopen(req, timeout=30) as response, open(filename, 'wb') as out_file:
            out_file.write(response.read())
        print("✅ 画像を保存しました:", filename)
        return True
    except urllib.error.HTTPError as e:
        print(f"画像生成API(Pollinations)が混雑しています (HTTPエラー {e.code})。代替のプレースホルダー画像をダウンロードします。")
    except Exception as e:
        print("画像生成APIでエラーが発生しました。代替のプレースホルダー画像をダウンロードします:", e)
        
    # フォールバック: 画像生成が失敗した場合、ダミー画像を取得
    try:
        # ランダムなおしゃれな画像（カフェや日常風景など）を取得
        fallback_url = "https://picsum.photos/800/600"
        req = urllib.request.Request(fallback_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as response, open(filename, 'wb') as out_file:
            out_file.write(response.read())
        print("✅ 代替画像(ランダム写真)を保存しました:", filename)
        return True
    except Exception as e:
        print("代替画像のダウンロードにも失敗しました:", e)
        return False

def update_html(posts):
    posts_html = ""
    for post in posts:
        image_html = f'<img src="{html.escape(post["image"])}" alt="日常の写真" class="post-image">' if post["image"] else ""
        post_html = f'''
        <article class="post">
            <div class="post-header">
                <h2 class="post-title">{html.escape(post["title"])}</h2>
                <div class="post-date">{html.escape(post["date"])}</div>
            </div>
            {image_html}
            <div class="post-content">{html.escape(post["content"])}</div>
        </article>
        '''
        posts_html += post_html

    final_html = HTML_TEMPLATE.format(posts_html=posts_html)
    with open(HTML_FILE, "w", encoding="utf-8") as f:
        f.write(final_html)

def main():
    if not os.path.exists(IMAGES_DIR):
        os.makedirs(IMAGES_DIR)

    # 既存の投稿データを読み込む
    posts = []
    if os.path.exists(POSTS_FILE):
        try:
            with open(POSTS_FILE, "r", encoding="utf-8") as f:
                posts = json.load(f)
        except json.JSONDecodeError:
            print("❌ 過去記事の読み込みに失敗。上書きを中止します。")
            sys.exit(1)
        if not isinstance(posts, list) or not all(isinstance(post, dict) for post in posts):
            print("❌ 過去記事の形式が不正です。上書きを中止します。")
            sys.exit(1)

    # 1. ブログ記事と画像プロンプトを生成 (過去の投稿をコンテキストとして渡す)
    new_post_data = generate_post(posts)
    if not new_post_data:
        print("❌ エラー: 記事の生成に失敗しました。")
        sys.exit(1)

    # 2. 画像を作成・保存
    timestamp = int(datetime.now().timestamp())
    image_filename = f"post_{timestamp}.jpg"
    image_path = os.path.join(IMAGES_DIR, image_filename)
    
    success = download_image(new_post_data["image_prompt"], image_path)
    
    # 3. 新しい投稿データを作成
    post_entry = {
        "id": timestamp,
        "date": datetime.now(JST).strftime("%Y-%m-%d %H:%M"),
        "title": new_post_data["title"],
        "topic": new_post_data["topic"],
        "content": new_post_data["content"],
        "image": f"images/{image_filename}" if success else ""
    }

    # 新しい投稿を先頭に追加
    posts.insert(0, post_entry)

    with open(POSTS_FILE, "w", encoding="utf-8") as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)

    # 5. HTMLを更新
    update_html(posts)

    print("🎉 ブログの更新が完了しました！")
    print(f"タイトル: {post_entry['title']}")
    print("index.htmlを開いて確認してください。")

if __name__ == "__main__":
    if not API_KEY or API_KEY == "あなたのAPIキーをここに入力":
        print("⚠️ エラー: Gemini APIキーが設定されていません。")
        print("スクリプト内のAPI_KEYを設定するか、環境変数 GEMINI_API_KEY を設定してください。")
    else:
        main()
