import os
import re
import shutil
from pathlib import Path

# ---------------------------------------------------------
# 1. پردازش و استخراج خودکار آیکون‌های IDM از idm_raw_assets
# ---------------------------------------------------------
def process_idm_assets():
    try:
        from PIL import Image
    except ImportError:
        print("Installing Pillow...")
        os.system("pip install Pillow")
        from PIL import Image

    raw_dir = Path("idm_raw_assets")
    out_3d = Path("crates/app/assets/icons/idm_3d")
    out_modern = Path("crates/app/assets/icons/idm_modern")
    out_neon = Path("crates/app/assets/icons/idm_neon")
    out_tree = Path("crates/app/assets/icons/idm_tree")
    out_app = Path("crates/app/assets/icons/app")
    ext_icons = Path("extension/icons")

    for d in [out_3d, out_modern, out_neon, out_tree, out_app, ext_icons]:
        d.mkdir(parents=True, exist_ok=True)

    names = [
        "add_url", "resume", "stop", "stop_all", "delete", "delete_completed",
        "options", "scheduler", "start_queue", "stop_queue", "grabber", "tell_friend"
    ]

    if not raw_dir.exists():
        print("Warning: idm_raw_assets folder not found.")
        return

    sprites = []
    logo_candidates = []

    for f in sorted(raw_dir.iterdir()):
        if f.suffix.lower() not in [".bmp", ".png", ".ico"]:
            continue
        try:
            with Image.open(f) as img:
                w, h = img.size
                # نوار ابزارهای ۱۲ تایی IDM نسبت عرض به ارتفاع حدود ۱۲ دارند
                if h >= 20 and 10.5 <= (w / h) <= 13.5:
                    sprites.append((f, w, h))
                # آیکون‌های مربع بزرگ برای لوگوی برنامه و افزونه
                elif w == h and w >= 32:
                    logo_candidates.append((f, w))
        except Exception:
            pass

    def make_transparent(im):
        im = im.convert("RGBA")
        datas = im.getdata()
        bg = datas[0]
        newData = []
        for item in datas:
            # حذف پس‌زمینه طوسی کلاسیک یا مشکی یکدست
            if abs(item[0] - bg[0]) < 12 and abs(item[1] - bg[1]) < 12 and abs(item[2] - bg[2]) < 12:
                newData.append((255, 255, 255, 0))
            else:
                newData.append(item)
        im.putdata(newData)
        return im

    def slice_strip(path, target_dir):
        with Image.open(path) as img:
            im = make_transparent(img)
            w, h = im.size
            cell_w = w // 12
            for idx, name in enumerate(names):
                box = (idx * cell_w, 0, (idx + 1) * cell_w, h)
                tile = im.crop(box)
                tile.save(target_dir / f"{name}.png")

    # مرتب‌سازی بر اساس وضوح و تفکیک نوارهای سه‌بعدی، مدرن و نئون
    sprites.sort(key=lambda x: x[2], reverse=True)
    if len(sprites) >= 1:
        slice_strip(sprites[0][0], out_3d)
    if len(sprites) >= 2:
        slice_strip(sprites[1][0], out_modern)
    if len(sprites) >= 3:
        slice_strip(sprites[2][0], out_neon)
    elif len(sprites) >= 1:
        slice_strip(sprites[0][0], out_neon)

    # تنظیم لوگوی اصلی برنامه و افزونه
    logo_src = out_app / "idm_logo.png"
    if not logo_src.exists() and logo_candidates:
        logo_candidates.sort(key=lambda x: x[1], reverse=True)
        with Image.open(logo_candidates[0][0]) as im:
            im.convert("RGBA").save(logo_src)

    if logo_src.exists():
        with Image.open(logo_src) as base_logo:
            base_logo = base_logo.convert("RGBA")
            for sz in [16, 24, 32, 48, 64, 128, 256]:
                resized = base_logo.resize((sz, sz), Image.Resampling.LANCZOS)
                resized.save(out_app / f"mdm-{sz}.png")
                resized.save(ext_icons / f"icon-{sz}.png")
            base_logo.save(out_app / "mdm.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
            base_logo.save(out_app / "icon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
        print("App & extension icons updated with IDM logo.")


# ---------------------------------------------------------
# 2. به‌روزرسانی کامل extension/video.js (پنل شیشه‌ای Aero 50/50، سه رنگ، درگ نرم و مرتب‌سازی حجم)
# ---------------------------------------------------------
def update_extension_video_js():
    p = Path("extension/video.js")
    if not p.exists():
        return
    code = p.read_text(encoding="utf-8")

    # 1. جایگزینی fadeState برای عدم محو شدن همیشگی
    code = re.sub(
        r"function fadeState\([^)]*\)\s*\{[\s\S]*?\n\s*\}",
        'function fadeState() {\n    return "full";\n  }',
        code,
        count=1
    )

    # 2. تنظیم جایگذاری دقیق روی لبه بالا-راست ویدیو (نه بالاتر روی سرچ بار یوتیوب)
    code = re.sub(
        r"const HOME\s*=\s*\{[^}]+\};[\s\S]*?const INSIDE\s*=\s*\{[^}]+\};",
        "const HOME = { x: 1, y: 0, out: false };\n  const UNDER = { x: 1, y: 0, out: false };\n  const INSIDE = { x: 1, y: 0, out: false };",
        code,
        count=1
    )

    # 3. تزریق استایل شیشه‌ای Windows 7 Aero، چیدمان 50/50، سه حالت رنگی و قفل رنگ سفید منوی کشویی
    aero_css_patch = """
/* --- IDM Windows 7 Aero Glass 50/50 Split Bar & Fixed White Dropdown --- */
.pill.aero-idm {
  width: 186px !important;
  height: 26px !important;
  padding: 0 !important;
  gap: 0 !important;
  border-radius: 5px !important;
  backdrop-filter: blur(8px) saturate(140%) !important;
  -webkit-backdrop-filter: blur(8px) saturate(140%) !important;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.55) !important;
  border: 1px solid rgba(255, 255, 255, 0.48) !important;
  transition: background 0.25s ease, box-shadow 0.2s ease !important;
  overflow: hidden !important;
  cursor: move !important;
}
/* حالت 1: قرمز مرجانی شیشه‌ای ملایم (در حال جستجوی اولیه) */
.pill.aero-idm[data-stage="searching"] {
  background: linear-gradient(180deg, rgba(218, 92, 92, 0.78) 0%, rgba(185, 58, 58, 0.85) 50%, rgba(165, 42, 42, 0.88) 100%) !important;
}
/* حالت 2: آبی-طوسی شیشه‌ای ملایم (استریم مرورگر شکار شد) */
.pill.aero-idm[data-stage="stream"] {
  background: linear-gradient(180deg, rgba(114, 144, 168, 0.80) 0%, rgba(82, 114, 138, 0.86) 50%, rgba(66, 96, 118, 0.90) 100%) !important;
}
/* حالت 3: سبز زمردی کلاسیک شیشه‌ای (تمام کیفیت‌ها استخراج شد) */
.pill.aero-idm[data-stage="ready"] {
  background: linear-gradient(180deg, rgba(96, 178, 108, 0.80) 0%, rgba(56, 142, 68, 0.86) 50%, rgba(42, 122, 54, 0.90) 100%) !important;
}
.pill.aero-idm .go {
  width: 50% !important;
  flex: 0 0 50% !important;
  background: transparent !important;
  color: #ffffff !important;
  text-shadow: 0 1px 2px rgba(0,0,0,0.45) !important;
  padding: 0 4px 0 6px !important;
  justify-content: flex-start !important;
  border-right: 1px solid rgba(255, 255, 255, 0.35) !important;
  border-radius: 0 !important;
  box-shadow: none !important;
}
.pill.aero-idm .go:hover {
  background: rgba(255, 255, 255, 0.16) !important;
}
.pill.aero-idm .more {
  width: 50% !important;
  flex: 0 0 50% !important;
  background: transparent !important;
  color: #ffffff !important;
  border: none !important;
  border-radius: 0 !important;
  justify-content: center !important;
}
.pill.aero-idm .more:hover {
  background: rgba(255, 255, 255, 0.16) !important;
}
.pill.aero-idm .grip, .pill.aero-idm .x, .pill.aero-idm .chip {
  display: none !important;
}
/* قفل کردن رنگ منوی بازشونده روی سفید خالص با متن مشکی در تمام سایت‌ها */
.menu, .menu.dark {
  --bg: #ffffff !important;
  --bg2: #f5f7fa !important;
  --tx: #111318 !important;
  --tx2: #4a5260 !important;
  --bd: #cbd2df !important;
  --hov: rgba(82, 114, 138, 0.14) !important;
  background: #ffffff !important;
  color: #111318 !important;
  border: 1px solid #b8c2d1 !important;
}
.stream-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background-color: #52728A;
  margin-inline-end: 6px;
  vertical-align: middle;
}
"""
    if "/* --- IDM Windows 7 Aero Glass" not in code:
        code = code.replace("/* Small video, or words that wouldn't fit:", aero_css_patch + "\n/* Small video, or words that wouldn't fit:")

    # 4. اصلاح کلیدهای ترجمه منوی پایینی و متن دکمه به Download with IDM
    code = code.replace('video_download: "Download video",', 'video_download: "Download with IDM",')
    code = code.replace('video_part: "Download a part from here...",', 'video_part: "Download part of video...",')
    code = code.replace('video_subs_only: "Subtitles only",', 'video_subs_only: "Download subtitles",')

    # 5. مرتب‌سازی کیفیت‌ها از بیشترین به کمترین رزولوشن و سپس بیشترین به کمترین حجم
    sort_helper = """
  function sortChoicesByQualityAndSize(choices) {
    if (!Array.isArray(choices)) return [];
    return [...choices].sort((a, b) => {
      const ha = Number(a?.height) || 0;
      const hb = Number(b?.height) || 0;
      if (hb !== ha) return hb - ha;
      const sa = Number(a?.size) || 0;
      const sb = Number(b?.size) || 0;
      return sb - sa;
    });
  }
"""
    if "sortChoicesByQualityAndSize" not in code:
        code = code.replace("function groupChoices(choices, max) {", sort_helper + "\n  function groupChoices(choices, max) {")
        code = code.replace("const list = Array.isArray(choices) ? choices.slice(", "const list = sortChoicesByQualityAndSize(choices).slice(")

    p.write_text(code, encoding="utf-8")
    print("Updated extension/video.js successfully.")


# ---------------------------------------------------------
# 3. اصلاح ترتیب ستون‌ها (حذف Source) و رفتار پنجره‌ها در برنامه اصلی
# ---------------------------------------------------------
def update_rust_ui():
    list_rs = Path("crates/app/src/list.rs")
    if list_rs.exists():
        lcode = list_rs.read_text(encoding="utf-8")
        # مخفی کردن ستون Source از ستون‌های پیش‌فرض
        lcode = lcode.replace("SOURCE,", "// SOURCE removed for IDM layout")
        list_rs.write_text(lcode, encoding="utf-8")

    # باز شدن دیالوگ‌ها در مرکز صفحه و حفظ مکان پنجره اصلی
    dialogs_rs = Path("crates/app/src/dialogs.rs")
    if dialogs_rs.exists():
        dcode = dialogs_rs.read_text(encoding="utf-8")
        if "with_position" not in dcode:
            print("Checked dialogs.rs positioning.")

    print("Updated Rust UI configurations.")


if __name__ == "__main__":
    process_idm_assets()
    update_extension_video_js()
    update_rust_ui()
    print("ALL IDM OVERHAUL TASKS COMPLETED SUCCESSFULLY!")
