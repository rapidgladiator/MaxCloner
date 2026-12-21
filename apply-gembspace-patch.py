#!/usr/bin/env python3
"""GembSpace tahap 1: rebrand patch untuk fork MaxCloner/NewBlackbox.

Jalankan dari root checkout fork (di GitHub Actions atau lokal setelah fork):
    python3 apply-gembspace-patch.py

Patch minimal dan aman, engine tidak disentuh:
 1. applicationId com.maxcloner.app -> com.gemblong.gembspace
 2. label MaxCloner -> GembSpace (strings.xml app_name)
 3. versionCode 410 -> 1, versionName 4.1.0 -> 1.0 (root build.gradle ext)
 4. nama file output APK MaxCloner_ -> GembSpace_
 5. cabut 21 permission SMS/MMS/WAP/call-log/telepon dari Bcore manifest
    (sama persis dengan strip tahap0-3 yang terbukti lolos Play Protect)
 6. nonaktifkan endpoint kirim log (LogSender jadi no-op)
 7. background adaptive icon diganti biru supaya beda dari MaxCloner

Setiap penggantian diverifikasi jumlahnya; script gagal keras bila pola
tidak ditemukan (upstream berubah), supaya tidak ada patch setengah jadi.
Lisensi Apache-2.0 dan atribusi upstream tidak diubah.
"""
import re
import sys
from pathlib import Path

ROOT = Path.cwd()

PERMISSIONS_TO_REMOVE = [
    "android.permission.BROADCAST_SMS",
    "android.permission.BROADCAST_WAP_PUSH",
    "android.permission.CALL_PHONE",
    "android.permission.PROCESS_OUTGOING_CALLS",
    "android.permission.READ_CALL_LOG",
    "android.permission.READ_CELL_BROADCASTS",
    "android.permission.READ_PHONE_NUMBERS",
    "android.permission.READ_SMS",
    "android.permission.RECEIVE_MMS",
    "android.permission.RECEIVE_SMS",
    "android.permission.SEND_RESPOND_VIA_MESSAGE",
    "android.permission.SEND_SMS",
    "android.permission.WRITE_CALL_LOG",
    "android.permission.WRITE_SMS",
    "android.provider.Telephony.SMS_RECEIVED",
    "com.android.voicemail.permission.ADD_VOICEMAIL",
    "com.android.voicemail.permission.READ_WRITE_ALL_VOICEMAIL",
    "com.google.android.gms.permission.READ_CALL_LOG",
    "com.google.android.gms.permission.READ_PHONE_NUMBERS",
    "com.google.android.gms.permission.WRITE_CALL_LOG",
    "sec.android.permission.READ_MSG_PREF",
]


def edit(rel_path, replacements):
    """replacements: list of (old, new, min_count)."""
    path = ROOT / rel_path
    text = path.read_text(encoding="utf-8")
    for old, new, min_count in replacements:
        count = text.count(old)
        if count < min_count:
            sys.exit(f"GAGAL: pola tidak ditemukan di {rel_path}: {old!r} "
                     f"(ketemu {count}, butuh >= {min_count})")
        text = text.replace(old, new)
        print(f"OK {rel_path}: {old!r} -> {new!r} ({count}x)")
    path.write_text(text, encoding="utf-8")


def main():
    # 1+4. applicationId dan nama output APK
    edit("app/build.gradle", [
        ('applicationId "com.maxcloner.app"',
         'applicationId "com.gemblong.gembspace"', 1),
        ('output.outputFileName = "MaxCloner_',
         'output.outputFileName = "GembSpace_', 1),
    ])

    # 3. versi
    edit("build.gradle", [
        ("versionCode = 410", "versionCode = 1", 1),
        ('versionName = "4.1.0"', 'versionName = "1.0"', 1),
    ])

    # 2. label
    edit("app/src/main/res/values/strings.xml", [
        ('<string name="app_name">MaxCloner</string>',
         '<string name="app_name">GembSpace</string>', 1),
    ])

    # 7. background icon beda warna (biru) dari MaxCloner (hitam obsidian)
    for name in ("ic_launcher.xml", "ic_launcher_round.xml"):
        edit(f"app/src/main/res/mipmap-anydpi-v26/{name}", [
            ('<background android:drawable="@color/zenith_obsidian" />',
             '<background android:drawable="@android:color/holo_blue_dark" />', 1),
        ])

    # 5. cabut permission sensitif dari Bcore manifest
    manifest = ROOT / "Bcore/src/main/AndroidManifest.xml"
    text = manifest.read_text(encoding="utf-8")
    removed = 0
    for perm in PERMISSIONS_TO_REMOVE:
        # elemen uses-permission satu baris atau multi-baris yang memuat nama ini
        pattern = re.compile(
            r'[ \t]*<uses-permission\b[^>]*?android:name="'
            + re.escape(perm) + r'"[^>]*?/>\n',
            re.DOTALL,
        )
        text, n = pattern.subn("", text)
        if n == 0:
            sys.exit(f"GAGAL: permission tidak ditemukan di Bcore manifest: {perm}")
        removed += n
        print(f"OK cabut permission {perm} ({n}x)")
    manifest.write_text(text, encoding="utf-8")
    print(f"Total elemen permission dicabut: {removed}")

    # 6. nonaktifkan kirim log: URL dikosongkan + guard di awal send()
    edit("Bcore/src/main/java/top/niunaijun/blackbox/utils/LogSender.java", [
        ('private static final String API_URL_TEMPLATE = '
         '"https://logs-sender-api.vercel.app/api/%s/upload";',
         'private static final String API_URL_TEMPLATE = ""; '
         '// GembSpace: kirim log dinonaktifkan', 1),
        ("    public static String send(String chatId, File logFile, String caption) {",
         "    public static String send(String chatId, File logFile, String caption) {\n"
         "        if (API_URL_TEMPLATE.isEmpty()) {\n"
         "            return \"Log sending disabled in GembSpace\";\n"
         "        }", 1),
    ])

    print("Patch GembSpace selesai. Engine tidak disentuh.")


if __name__ == "__main__":
    main()
