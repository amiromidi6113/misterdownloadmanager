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
        os.system("pip install Pillow")
        from PIL import Image

    raw_dir = Path("idm_raw_assets")
    assets_icons = Path("crates/app/assets/icons")
    out_3d = assets_icons / "idm_3d"
    out_modern = assets_icons / "idm_modern"
    out_neon = assets_icons / "idm_neon"
    out_tree = assets_icons / "idm_tree"
    out_app = assets_icons / "app"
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
                if h >= 20 and 10.5 <= (w / h) <= 13.5:
                    sprites.append((f, w, h))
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

    sprites.sort(key=lambda x: x[2], reverse=True)
    if len(sprites) >= 1:
        slice_strip(sprites[0][0], out_3d)
    if len(sprites) >= 2:
        slice_strip(sprites[1][0], out_modern)
    if len(sprites) >= 3:
        slice_strip(sprites[2][0], out_neon)
    elif len(sprites) >= 1:
        slice_strip(sprites[0][0], out_neon)

    for theme_dir in assets_icons.iterdir():
        if theme_dir.is_dir() and theme_dir.name not in ["app", "idm_3d", "idm_modern", "idm_neon", "idm_tree"]:
            src_strip = out_neon if "aero" in theme_dir.name or "modern" in theme_dir.name else out_3d
            if src_strip.exists():
                for png in src_strip.glob("*.png"):
                    target_file = theme_dir / png.name
                    if target_file.exists():
                        shutil.copy2(png, target_file)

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
# 2. به‌روزرسانی کامل extension/video.js (نوار ۵۰/۵۰ شیشه‌ای + درگ آزاد + کلیک مستقیم)
# ---------------------------------------------------------
def update_extension_video_js():
    p = Path("extension/video.js")
    if not p.exists():
        return
    code = p.read_text(encoding="utf-8")

    # حذف محو شدن دکمه
    code = re.sub(
        r"function fadeState\([^)]*\)\s*\{[\s\S]*?\n\s*\}",
        'function fadeState() {\n    return "full";\n  }',
        code,
        count=1
    )

    # حذف پرش خودکار و قفل موقعیت اولیه در گوشه بالا-راست ویدیو
    code = re.sub(
        r"const HOME\s*=\s*\{[^}]+\};[\s\S]*?const INSIDE\s*=\s*\{[^}]+\};",
        "const HOME = { x: 1, y: 0, out: false, free: true };\n  const UNDER = { x: 1, y: 0, out: false, free: true };\n  const INSIDE = { x: 1, y: 0, out: false, free: true };",
        code,
        count=1
    )
    code = re.sub(
        r"function spot\([^)]*\)\s*\{[\s\S]*?\n\s*\}",
        "function spot() {\n    return chosen ? place : HOME;\n  }",
        code,
        count=1
    )

    # درگ نرم و آزاد بدون اسنپ پیکسلی اجباری به لبه‌ها
    free_snap_js = """function snap(at) {
    const n = (v) => Math.min(1, Math.max(0, Number.isFinite(Number(v)) ? Number(v) : 0));
    return {
      x: n(at && at.x),
      y: n(at && at.y),
      out: Boolean(at && at.out),
      side: at && at.side,
      free: true,
      exact: true
    };
  }"""
    code = re.sub(
        r"function snap\([^)]*\)\s*\{[\s\S]*?\n\s*\}",
        free_snap_js,
        code,
        count=1
    )

    # امکان درگ از روی کل نوار ۵۰-۵۰ (نه فقط نقطه‌های grip) بدون تداخل با کلیک
    code = code.replace("grip.addEventListener(\"pointerdown\"", "pill.addEventListener(\"pointerdown\"")
    code = code.replace("grip.setPointerCapture(e.pointerId);", "pill.setPointerCapture(e.pointerId);")
    code = code.replace("grip.addEventListener(\"pointermove\"", "pill.addEventListener(\"pointermove\"")
    code = code.replace("grip.addEventListener(\"pointerup\"", "pill.addEventListener(\"pointerup\"")
    code = code.replace("grip.addEventListener(\"pointercancel\"", "pill.addEventListener(\"pointercancel\"")
    code = code.replace("grip.addEventListener(\"lostpointercapture\"", "pill.addEventListener(\"lostpointercapture\"")

    # اطمینان از اینکه کلیک نیمه چپ (.go) مستقیماً اولین گزینه (کیفیت قفل‌شده در تنظیمات) را دانلود می‌کند
    code = code.replace(
        'go.addEventListener("click", (e) => {\n    if (e.isTrusted && !pill.classList.contains("bare")) download();\n  });',
        'go.addEventListener("click", (e) => {\n    if (!e.isTrusted || pill.classList.contains("bare")) return;\n    e.stopPropagation();\n    download(null, false);\n  });'
    )

    # نمایش نام کیفیت قفل‌شده (مثل Minimal یا 144p) روی چیپ دکمه
    code = code.replace(
        'if (c.audio === true) return t("video_tab_audio");',
        'if (String(c.label || "").startsWith("Minimal")) return "Minimal";\n    if (c.audio === true) return t("video_tab_audio");'
    )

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
  background: linear-gradient(180deg, rgba(218, 92, 92, 0.78) 0%, rgba(185, 58, 58, 0.85) 50%, rgba(165, 42, 42, 0.88) 100%) !important;
}
.pill.aero-idm[data-stage="searching"] {
  background: linear-gradient(180deg, rgba(218, 92, 92, 0.78) 0%, rgba(185, 58, 58, 0.85) 50%, rgba(165, 42, 42, 0.88) 100%) !important;
}
.pill.aero-idm[data-stage="stream"] {
  background: linear-gradient(180deg, rgba(114, 144, 168, 0.80) 0%, rgba(82, 114, 138, 0.86) 50%, rgba(66, 96, 118, 0.90) 100%) !important;
}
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

    code = code.replace('video_download: "Download video",', 'video_download: "Download with IDM",')
    code = code.replace('video_part: "Download a part from here...",', 'video_part: "Download part of video...",')
    code = code.replace('video_subs_only: "Subtitles only",', 'video_subs_only: "Download subtitles",')
    code = code.replace('pill.className = "pill"', 'pill.className = "pill aero-idm"')

    # موتور ۳ رنگه (قرمز -> آبی-طوسی -> سبز)
    smart_engine_js = """
  function updateSmartBarStage(pill, state) {
    if (!pill) return;
    if (state === "ready" || (Array.isArray(state?.choices) && state.choices.length > 0)) {
      pill.setAttribute("data-stage", "ready");
    } else if (state === "stream" || state?.hasStream || state?.directUrl) {
      pill.setAttribute("data-stage", "stream");
    } else {
      pill.setAttribute("data-stage", "searching");
    }
  }
"""
    if "updateSmartBarStage" not in code:
        code = code.replace("function groupChoices(choices, max) {", smart_engine_js + "\n  function groupChoices(choices, max) {")
        stream_watcher = """
  setInterval(() => {
    try {
      const pills = document.querySelectorAll('.pill.aero-idm');
      if (!pills.length) return;
      const c = video ? describeNow(video) : null;
      const look = c ? lookOf(c) : null;
      const hasDirectStream = Array.from(document.querySelectorAll('video')).some(v => v.currentSrc && !v.currentSrc.startsWith('blob:'));
      pills.forEach(p => {
        if (look && (look.file || (look.state === 'ready' && Array.isArray(look.choices) && look.choices.length > 0))) {
          p.setAttribute('data-stage', 'ready');
        } else if (hasDirectStream) {
          p.setAttribute('data-stage', 'stream');
        } else {
          p.setAttribute('data-stage', 'searching');
        }
      });
    } catch (e) {}
  }, 400);
"""
        code = code.replace("})();", stream_watcher + "\n})();")

    p.write_text(code, encoding="utf-8")
    print("Updated extension/video.js successfully.")

# ---------------------------------------------------------
# 3. اصلاح دقیق فایل‌های Rust (list.rs, dialogs.rs, app.rs, options.rs, resolve.rs)
# ---------------------------------------------------------
def update_rust_ui():
    # الف) list.rs: مخفی کردن امن ستون Source و رسم خطوط شبکه‌ای در حالت خالی جدول
    list_rs = Path("crates/app/src/list.rs")
    if list_rs.exists():
        lcode = list_rs.read_text(encoding="utf-8")
        # بازگرداندن کامنت اشتباه قبلی در صورت وجود
        lcode = lcode.replace("/* SOURCE removed */", "SOURCE,")
        # مخفی کردن ستون Source (اسلات 9) به صورت پیش‌فرض
        old_vis = """const DEFAULT_VISIBLE: [bool; COLS] = [
    true, true, true, true, true, true, true, true, true, true, true, true, true, true, false,
    false,
];"""
        new_vis = """const DEFAULT_VISIBLE: [bool; COLS] = [
    true, true, true, true, true, true, true, true, true, false, true, true, true, true, false,
    false,
];"""
        lcode = lcode.replace(old_vis, new_vis)

        # رسم خطوط افقی و عمودی جدول حتی زمانی که لیست خالی است
        old_empty_h = """        // An empty list has no grid (the empty state stands alone).
        if !rows.is_empty() {
            fill(&bp, cl, gy, rr, gy, GRID_H());
        }"""
        new_empty_h = """        fill(&bp, cl, gy, rr, gy, GRID_H());"""
        lcode = lcode.replace(old_empty_h, new_empty_h)

        old_empty_v = """    for (_, _, x1) in cols.iter().filter(|_| !rows.is_empty()) {
        // On the column's last pixel, under its header's divider: one straight line from the
        // header down (#924: it sat a pixel to the right, on the next column's first).
        fill(&bp, *x1, body_top, *x1, rb, GRID_V_RIGHT());
    }"""
        new_empty_v = """    for (_, _, x1) in &cols {
        fill(&bp, *x1, body_top, *x1, rb, GRID_V_RIGHT());
    }"""
        lcode = lcode.replace(old_empty_v, new_empty_v)
        list_rs.write_text(lcode, encoding="utf-8")

    # ب) dialogs.rs: باز شدن پنجره‌ها در مرکز صفحه و جلوگیری از انباشته شدن
    dialogs_rs = Path("crates/app/src/dialogs.rs")
    if dialogs_rs.exists():
        dcode = dialogs_rs.read_text(encoding="utf-8")
        dcode = dcode.replace(
            "fn stacking(ctx: &egui::Context) -> bool {\n    ctx.data(|d| d.get_temp::<bool>(egui::Id::unique(STACKING)))\n        .unwrap_or(true)\n}",
            "fn stacking(_ctx: &egui::Context) -> bool {\n    false\n}"
        )
        dcode = dcode.replace(
            "let mut p = (main.center() + cascade_offset(ctx, key) - outer / 2.0).round();\n    let area = crate::scale::work_area(ctx, main.center());",
            "let area = crate::scale::work_area(ctx, main.center());\n    let anchor = area.map_or_else(|| main.center(), |a| a.center());\n    let mut p = (anchor + cascade_offset(ctx, key) - outer / 2.0).round();"
        )
        dialogs_rs.write_text(dcode, encoding="utf-8")

    # ج) app.rs: مخفی کردن Torrents در سایدبار و غیرفعال کردن آپدیت خودکار
    app_rs = Path("crates/app/src/app.rs")
    if app_rs.exists():
        acode = app_rs.read_text(encoding="utf-8")
        acode = acode.replace(
            "for c in Category::named() {",
            "for c in Category::named().into_iter().filter(|c| *c != Category::Torrents || self.settings.torrent_associations == Some(true)) {"
        )
        acode = acode.replace(
            "fn auto_update_check(&mut self, ctx: &egui::Context) {",
            "fn auto_update_check(&mut self, _ctx: &egui::Context) {\n        if true { return; }"
        )
        app_rs.write_text(acode, encoding="utf-8")

    # د) options.rs: افزودن 144p به منوی کیفیت پیش‌فرض
    options_rs = Path("crates/app/src/options.rs")
    if options_rs.exists():
        ocode = options_rs.read_text(encoding="utf-8")
        ocode = ocode.replace(
            '"240p",\n                         "Minimal (lowest video + lowest audio)",',
            '"240p",\n                         "144p",\n                         "Minimal (lowest video + lowest audio)",'
        )
        ocode = ocode.replace(
            'let q_values = ["best", "1080", "720", "480", "360", "240", "minimal"];',
            'let q_values = ["best", "1080", "720", "480", "360", "240", "144", "minimal"];'
        )
        options_rs.write_text(ocode, encoding="utf-8")

    # هـ) resolve.rs: قرار دادن کیفیت قفل‌شده کاربر (مثل Minimal یا 144p) در صدر لیست برای دانلود فوری با کلیک چپ
    resolve_rs = Path("crates/tools/src/resolve.rs")
    if resolve_rs.exists():
        rcode = resolve_rs.read_text(encoding="utf-8")
        pin_logic = """    if let Some(cfg_dir) = dirs::config_dir() {
        let q_file = cfg_dir
            .join("misterdownloadmanager")
            .join("default_video_quality.txt");
        if let Ok(pref) = std::fs::read_to_string(q_file) {
            let pref = pref.trim();
            if pref == "minimal" {
                if let Some(idx) = out.iter().position(|c| c.label.starts_with("Minimal")) {
                    let chosen = out.remove(idx);
                    out.insert(0, chosen);
                }
            } else if let Ok(target_h) = pref.parse::<u32>() {
                if let Some(p) = pick(&out, Some(target_h)) {
                    let idx = p.index;
                    if idx < out.len() {
                        let chosen = out.remove(idx);
                        out.insert(0, chosen);
                    }
                }
            }
        }
    }
    out"""
        if "default_video_quality.txt" not in rcode:
            # جایگزینی آخرین return در تابع choices(v: &Video, can_merge: bool)
            rcode = rcode.replace(
                '    // FLAC (#70): lossless from a lossy source, about 900 kbit/s for 48 kHz stereo.\n        out.push(Choice {\n            label: format!("{AUDIO_ONLY} FLAC"),\n            selector: FLAC.into(),\n            ext: "flac".into(),\n            size: size(900),\n            approx: true,\n            ..Default::default()\n        });\n    }\n    out',
                '    // FLAC (#70): lossless from a lossy source, about 900 kbit/s for 48 kHz stereo.\n        out.push(Choice {\n            label: format!("{AUDIO_ONLY} FLAC"),\n            selector: FLAC.into(),\n            ext: "flac".into(),\n            size: size(900),\n            approx: true,\n            ..Default::default()\n        });\n    }\n' + pin_logic
            )
            resolve_rs.write_text(rcode, encoding="utf-8")

    print("Updated Rust UI and resolver configurations successfully.")

if __name__ == "__main__":
    process_idm_assets()
    update_extension_video_js()
    update_rust_ui()
    print("ALL IDM OVERHAUL TASKS COMPLETED SUCCESSFULLY!")
