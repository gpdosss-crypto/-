#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
====================================================================
  أداة استخراج كوكيز يوتيوب  |  YouTube Cookies Exporter
====================================================================
  * تعمل تلقائياً بالكامل — شغّلها فقط وستقوم بكل شيء
  * تثبّت متطلباتها بنفسها (yt-dlp) إن لم تكن موجودة
  * تفحص كل المتصفحات المثبّتة لديك (كروم، إيدج، فايرفوكس، بريف...)
  * تستخرج كوكيز يوتيوب وجوجل فقط (لا تلمس كوكيز المواقع الأخرى)
  * تنتج ملف youtube_cookies.txt جاهزاً للإرسال
  * لا ترسل أي بيانات عبر الإنترنت — كل شيء يتم محلياً على جهازك
====================================================================
  التشغيل:  python youtube_cookies_tool.py   (أو بالنقر المزدوج)
====================================================================
"""

import importlib
import os
import subprocess
import sys
import time

# ----------------------------- الإعدادات -----------------------------

# المتصفحات المدعومة (بترتيب الأولوية — الأكثر استخداماً أولاً)
BROWSERS = ['chrome', 'edge', 'firefox', 'brave', 'opera',
            'vivaldi', 'chromium', 'whale', 'safari']

AR_NAMES = {
    'chrome': 'جوجل كروم', 'edge': 'مايكروسوفت إيدج', 'firefox': 'فايرفوكس',
    'brave': 'بريف', 'opera': 'أوبرا', 'vivaldi': 'فيفالدي',
    'chromium': 'كروميوم', 'whale': 'نافر ويل', 'safari': 'سفاري',
}

# نطاقات يوتيوب/جوجل فقط — حمايةً لخصوصية بقية مواقعك
KEEP_KEYWORDS = ('youtube', 'google', 'ytimg', 'gstatic', 'gvt1', 'ggpht')

# كوكيز تؤكد أن صاحبها مسجّل الدخول فعلاً
LOGIN_COOKIE_NAMES = {'SID', 'HSID', 'SSID', 'SAPISID', 'LSID',
                      'LOGIN_INFO', '__Secure-3PAPISID', '__Secure-1PAPISID',
                      '__Secure-3PSID', '__Secure-1PSID'}

OUTPUT_NAME = 'youtube_cookies.txt'


# ----------------------------- أدوات مساعدة -----------------------------

def fix_console():
    """ضمان طباعة العربية بشكل صحيح على أي نظام"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass


def say(msg=''):
    print(msg, flush=True)


def ensure_yt_dlp():
    """تثبيت yt-dlp تلقائياً إن لم يكن موجوداً"""
    try:
        import yt_dlp  # noqa: F401
        return True
    except ImportError:
        pass

    say('[*] جارٍ تثبيت المكتبة المطلوبة (yt-dlp) للمرة الأولى فقط...')
    attempts = [
        [sys.executable, '-m', 'pip', 'install', '-q', 'yt-dlp'],
        [sys.executable, '-m', 'pip', 'install', '-q', '--user', 'yt-dlp'],
        [sys.executable, '-m', 'pip', 'install', '-q',
            '--break-system-packages', 'yt-dlp'],
    ]
    for cmd in attempts:
        try:
            result = subprocess.run(
                cmd, capture_output=True, timeout=300)
            if result.returncode == 0:
                importlib.invalidate_caches()
                try:
                    import yt_dlp  # noqa: F401
                    say('[OK] تم التثبيت بنجاح')
                    return True
                except ImportError:
                    continue
        except Exception:
            continue

    say('[X] فشل تثبيت yt-dlp — تحقق من اتصالك بالإنترنت ثم أعد المحاولة')
    return False


class SilentLogger:
    """إسكات رسائل yt-dlp الإنجليزية لتقرير نظيف بالعربية"""

    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        pass


def friendly_error(browser, err):
    """ترجمة الأخطاء التقنية إلى رسائل عربية مفيدة"""
    e = str(err).lower()
    if 'could not find' in e or isinstance(err, FileNotFoundError):
        return 'غير مثبّت على هذا الجهاز'
    if 'could not get chromium' in e and 'keyring' in e:
        return 'تعذّر فك التشفير (مفتاح النظام) — جرّب التشغيل كمسؤول'
    if 'failed to decrypt' in e or 'decrypt' in e or 'app-bound' in e:
        return 'فشل فك التشفير — أغلق المتصفح ثم أعد التشغيل كمسؤول'
    if 'database is locked' in e:
        return 'المتصفح يشتغل ويقفل الملف — أغلقه تماماً ثم أعد المحاولة'
    if 'keychain' in e or 'password' in e:
        return 'طلب كلمة مرور النظام — أدخل كلمة مرور جهازك عند ظهورها'
    return str(err)[:110]


# ----------------------------- المنطق الرئيسي -----------------------------

def extract_from_all_browsers():
    """محاولة الاستخراج من كل متصفح، وإرجاع النتائج والأخطاء"""
    from yt_dlp.cookies import extract_cookies_from_browser

    results, errors = {}, {}
    for browser in BROWSERS:
        name = AR_NAMES.get(browser, browser)
        try:
            jar = extract_cookies_from_browser(browser, logger=SilentLogger())
            results[browser] = jar
            say(f'  [OK] {name}: تمت القراءة')
        except Exception as err:
            errors[browser] = friendly_error(browser, err)
            say(f'  [--] {name}: {errors[browser]}')
    return results, errors


def filter_youtube_cookies(jars):
    """دمج كوكيز كل المتصفحات والاحتفاظ بنطاقات يوتيوب/جوجل فقط"""
    from yt_dlp.cookies import _merge_cookie_jars
    from yt_dlp.utils import YoutubeDLCookieJar

    merged = _merge_cookie_jars(jars)
    filtered = YoutubeDLCookieJar()
    for cookie in merged:
        domain = (cookie.domain or '').lower()
        if any(k in domain for k in KEEP_KEYWORDS):
            filtered.set_cookie(cookie)
    return filtered


def login_state(jar):
    """هل الكوكيز تحتوي على جلسة دخول فعلية؟"""
    names = {c.name for c in jar}
    return bool(names & LOGIN_COOKIE_NAMES)


def main():
    fix_console()
    say()
    say('=' * 64)
    say('     أداة استخراج كوكيز يوتيوب — تعمل تلقائياً بالكامل')
    say('=' * 64)
    say()
    say('[1/3] تجهيز البيئة...')

    if not ensure_yt_dlp():
        return finish(1)

    say()
    say('[2/3] فحص المتصفحات واستخراج الكوكيز (قد يستغرق ثوانٍ)...')
    jars, errors = extract_from_all_browsers()

    if not jars:
        say()
        say('[X] لم أجد أي متصفح يمكن قراءة كوكيزه.')
        say('    الحل: ثبّت أي متصفح (كروم/إيدج/فايرفوكس) وسجّل دخولك')
        say('    إلى يوتيوب فيه مرة واحدة، ثم أعد تشغيل هذه الأداة.')
        return finish(1)

    say()
    say('[3/3] تجهيز الملف النهائي...')
    jar = filter_youtube_cookies(list(jars.values()))
    count = len(jar)

    if count == 0:
        say()
        say('[X] وجدت متصفحات لكن بدون أي كوكيز يوتيوب/جوجل.')
        say('    الحل: افتح youtube.com في أي متصفح، سجّل دخولك،')
        say('    تصفّح قليلاً، ثم أعد تشغيل هذه الأداة.')
        return finish(1)

    out_path = os.path.join(os.path.dirname(
        os.path.abspath(__file__)), OUTPUT_NAME)
    jar.save(out_path, ignore_discard=True, ignore_expires=True)

    size_kb = os.path.getsize(out_path) / 1024
    logged_in = login_state(jar)

    say()
    say('=' * 64)
    say('  [OK] تم بنجاح!')
    say('=' * 64)
    say(f'  الملف الجاهز : {out_path}')
    say(f'  عدد الكوكيز  : {count}  (الحجم: {size_kb:.1f} KB)')
    if logged_in:
        say('  حالة الدخول  : نعم — الكوكيز تحتوي جلسة دخول صالحة')
    else:
        say('  حالة الدخول  : تحذير — لم أجد كوكيز تسجيل دخول واضحة!')
        say('  (إن لم تكن مسجلاً في يوتيوب فلن يعمل التنزيل)')
    say()
    say('  الخطوة التالية:')
    say(f'  1) أرسل الملف "{OUTPUT_NAME}" إلى المساعد في المحادثة')
    say('  2) أرسل روابط المقاطع المطلوبة')
    say('  3) سيقوم المساعد بتنزيلها فوراً')
    say()
    say('  تنبيه أمان: هذا الملف يمثل جلسة دخولك — لا تشاركه مع')
    say('  أي شخص آخر. يُنصح باستخدام حساب جوجل ثانوي لليوتيوب.')
    return finish(0)


def finish(code):
    """إبقاء النافذة مفتوحة عند النقر المزدوج"""
    if '--nopause' not in sys.argv:
        try:
            input('\nاضغط Enter للإغلاق...')
        except (EOFError, KeyboardInterrupt):
            pass
    sys.exit(code)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        say('\n[!] تم الإلغاء بواسطة المستخدم')
        sys.exit(130)
    except Exception as exc:
        say(f'\n[X] خطأ غير متوقع: {exc}')
        import traceback
        traceback.print_exc()
        finish(1)
