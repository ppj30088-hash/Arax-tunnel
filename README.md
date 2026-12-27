# Arax-tunnel

[راهنمای فارسی](#fa)

Early Linux preview for pairing two Linux hosts over WireGuard, QUIC or TCP + TLS 1.3. Rust runs the menu and embeds a Python TLS helper. WireGuard peers generate their own private keys. Pairing saves a configuration. Start the interface separately with option 03. Port forwarding and firewall configuration are manual.

## Install on both hosts

On Debian 12+ or Ubuntu 22.04+ run this command on each server with curl installed and root or sudo access. Review [get.sh](get.sh) and [install.sh](install.sh) before running.

```sh
curl -fsSL https://raw.githubusercontent.com/ppj30088-hash/Arax-tunnel/main/get.sh | sh
```

The installer downloads main, installs missing packages through APT, compiles locally and installs `/usr/local/bin/arax`. It may ask for your sudo password. No shell restart or Cargo setup is needed. It also refreshes an older Arax Cargo binary in ~/.local/bin when detected.

Run `arax` in a private directory on each server. The configuration is saved in the current directory and existing files are never overwritten.

## Main menu

Run `arax` in the directory containing your configuration. Options 01 and 02 pair the hosts. Option 03 shows transport status and can start or stop a trusted configuration as root. The status banner detects a local interface, not a successful handshake.

- **04** lists listening sockets. **05** pings the peer. For **06**, select receive on one side and send on the other within 60 seconds. Allow TCP 5201 only between the tunnel peers for this test.
- **07** displays traffic counters for ten seconds. **08** copies arax.conf to arax.conf.bak or restores it without overwriting existing files. Both files contain private keys.
- **09** reads kernel logs where permitted. **10** shows update instructions and **11** shows removal instructions. Automatic rollback and port mapping are pending.

## Pair

1. On the Iran host select **1 · Iran** first. Arax queries api.ipify.org over HTTPS for your public IP. This reveals the requesting IP to that service. Confirm with y only if the other host can reach that address. Otherwise enter IPv4 or IPv6 manually. There is no country check.
2. Enter an unused port. Allow the Kharej host to reach this number over TCP during setup and UDP for WireGuard or QUIC. TCP + TLS keeps using TCP after pairing. Forward both through NAT if necessary. Keep management access separate.
3. Select **1 WireGuard** (recommended), **2 QUIC** or **3 TCP + TLS 1.3**, then a profile. Enter selects WireGuard and High. Medium, High and Max are saved preferences only. No speed tuning is applied yet.
4. Keep the menu open. Transfer the entire ARAX1 or ARAX2 line privately through an authenticated channel. Anyone holding it can claim the peer slot. The temporary TLS listener binds all interfaces of the chosen address family for up to ten minutes and closes after one successful pairing.
5. On Kharej choose **2 · Kharej** and paste only the code. The client verifies the certificate fingerprint in the code before sending the token. Confirm both hosts saved arax.conf. Close the temporary TCP firewall rule only for WireGuard and QUIC.
6. If either side fails, check addresses, NAT, TCP and port conflicts. Stop the waiting process with Ctrl+C. Inspect any partial files and move them into private storage before restarting on both hosts. Never post codes or configurations.

## QUIC and TCP + TLS 1.3 (experimental)

Update both hosts first. To switch protocols, stop the old interface and pair again from a new private directory on each host. Existing configurations stay unchanged. Kharej receives the selected protocol with the pairing code. Never use wg-quick with the JSON configuration for these modes.

The installer fetches aioquic from PyPI in a private virtual environment. Both new modes require systemd and Linux TUN with network administration privileges. From the configuration directory, run `sudo arax`, then **03 → 2** on Iran first and Kharej second. Verify using **05**. Stop with **03 → 3**. The temporary service does not start after reboot. For errors use `sudo journalctl -u arax-transport -n 20`.

These modes carry IPv4 between the two private peer addresses over a single reliable stream. The client trusts the server certificate received during pairing and authenticates with a separate random secret inside the encrypted channel. Keep both files private. Pair again before the 365-day certificate expires. No public inbound forwarding is configured.

## WireGuard activation and checks

Check the files first. The peer addresses 10.77.0.1 (Iran) and 10.77.0.2 (Kharej) must be unused. Only the peer /32 is routed. On each host, run the following from the private directory.

```sh
sudo wg-quick up "$PWD/arax.conf"
sudo wg show arax
```

From Kharej run `ping -c 3 10.77.0.1` and check for a recent handshake with `sudo wg show arax`. If absent, check UDP reachability. If ping fails despite a handshake, check routes and ICMP policies. Test the actual service separately. Both TCP and UDP can travel inside WireGuard. A service bound only to localhost is unreachable via its tunnel address. Check the listener, firewall, return route and MTU. A public inbound needs separate forwarding. WireGuard does not hide endpoint IPs.

Stop on each host with `sudo wg-quick down "$PWD/arax.conf"`. To uninstall the binary run `sudo rm /usr/local/bin/arax`. Retire obsolete keys and remove unused firewall rules. For a local pairing test with Cargo run `cargo build && python3 tests/pair.py` from the source directory.

<a id="fa"></a>
<div dir="rtl">

# راهنمای فارسی Arax

این نسخهٔ آزمایشی لینوکس برای جفت‌سازی دو سرور با وایرگارد، QUIC یا TCP + TLS 1.3 است. منو با Rust نوشته شده و برای جفت‌سازی از Python و TLS استفاده می‌کند. کلید خصوصی هر سرور روی همان سرور ساخته می‌شود. پس از جفت‌سازی برای فعال‌سازی رابط از گزینهٔ ۰۳ استفاده کنید. انتقال پورت و تنظیم فایروال دستی است.

## نصب روی هر دو سرور

روی دبیان ۱۲ به بالا یا اوبونتو ۲۲٫۰۴ به بالا با دسترسی root یا sudo و ابزار curl، دستور زیر را روی هر دو سرور اجرا کنید. قبل از اجرا [get.sh](get.sh) و [install.sh](install.sh) را بررسی کنید.

</div>

```sh
curl -fsSL https://raw.githubusercontent.com/ppj30088-hash/Arax-tunnel/main/get.sh | sh
```

<div dir="rtl">

نصاب سورس شاخهٔ main را دریافت می‌کند، بسته‌های لازم را با APT نصب می‌کند و پس از کامپایل، دستور `/usr/local/bin/arax` را می‌سازد. ممکن است رمز sudo را بخواهد. نیازی به باز کردن دوبارهٔ ترمینال یا نصب دستی Cargo نیست. اگر نسخهٔ قبلی Arax با Cargo در مسیر محلی کاربر شناسایی شود، آن را هم به‌روز می‌کند.

در یک پوشهٔ خصوصی روی هر سرور دستور `arax` را بزنید. فایل تنظیمات در پوشهٔ فعلی ذخیره می‌شود. برنامه فایل موجود `arax.conf` را بازنویسی نمی‌کند.

## منوی اصلی

در پوشهٔ تنظیمات دستور `arax` را بزنید. گزینه‌های ۰۱ و ۰۲ برای جفت‌سازی هستند. گزینهٔ ۰۳ وضعیت ارتباط را نمایش می‌دهد و با دسترسی root می‌تواند رابط را با فایل مورد اعتماد شما فعال یا متوقف کند. وجود رابط به‌تنهایی برقراری ارتباط را تأیید نمی‌کند.

- گزینهٔ ۰۴ پورت‌های در حال شنود را نشان می‌دهد. گزینهٔ ۰۵ پینگ می‌گیرد. برای تست سرعت با ۰۶ روی یک سرور دریافت و تا ۶۰ ثانیه بعد روی سرور دیگر ارسال را انتخاب کنید. فقط بین دو طرف تونل به TCP روی پورت ۵۲۰۱ اجازهٔ دسترسی بدهید.
- گزینهٔ ۰۷ شمارنده‌های ترافیک را ده ثانیه نشان می‌دهد. گزینهٔ ۰۸ از فایل تنظیمات در `arax.conf.bak` نسخهٔ پشتیبان می‌گیرد یا آن را بازیابی می‌کند. فایل موجود بازنویسی نمی‌شود. هر دو فایل حاوی کلید خصوصی هستند.
- گزینهٔ ۰۹ گزارش‌های کرنل را در صورت داشتن دسترسی نشان می‌دهد. ۱۰ و ۱۱ به‌ترتیب راهنمای به‌روزرسانی و حذف هستند. بازگشت خودکار به نسخهٔ قبلی و انتقال پورت هنوز پیاده‌سازی نشده‌اند.

## جفت‌سازی

۱. ابتدا روی سرور ایران گزینهٔ **Iran** را بزنید. برنامه IP عمومی را از طریق HTTPS از api.ipify.org می‌گیرد. این سرویس IP درخواست‌کننده را می‌بیند. اگر آدرس از سرور خارج قابل دسترسی است با `y` تأیید کنید. در غیر این صورت IPv4 یا IPv6 را دستی وارد کنید. برنامه کشور را تشخیص نمی‌دهد.

۲. یک پورت آزاد انتخاب کنید. از سمت سرور خارج دسترسی TCP به این شماره برای جفت‌سازی و UDP برای وایرگارد یا QUIC لازم است. در حالت TCP + TLS پس از جفت‌سازی هم TCP باید باز بماند. در صورت وجود NAT هر دو را هدایت کنید. پورت مدیریت را جدا نگه دارید.

۳. یکی از گزینه‌های ۱ وایرگارد (پیشنهادی)، ۲ QUIC یا ۳ TCP + TLS 1.3 و سپس حالت سرعت را انتخاب کنید. Enter به‌ترتیب WireGuard و High را انتخاب می‌کند. در این نسخه Medium و High و Max فقط ذخیره می‌شوند و هنوز روی سرعت اثری ندارند.

۴. منوی ایران را باز نگه دارید. تمام خطی را که با ARAX1 یا ARAX2 شروع می‌شود از کانالی امن و احرازهویت‌شده منتقل کنید. دارندهٔ کد می‌تواند سرور خود را جفت کند. برنامه روی همهٔ رابط‌های خانوادهٔ آدرس انتخاب‌شده حداکثر ده دقیقه منتظر می‌ماند و پس از یک جفت‌سازی موفق، پورت موقت TCP را می‌بندد.

۵. روی سرور خارج گزینهٔ **Kharej** را بزنید و فقط کد را وارد کنید. برنامه قبل از ارسال توکن اثر انگشت گواهی را با کد تطبیق می‌دهد. ذخیرهٔ فایل را روی هر دو سرور بررسی کنید و فقط برای وایرگارد یا QUIC قانون موقت TCP را از فایروال بردارید.

۶. در صورت خطا، IP، تنظیمات NAT، دسترسی TCP و تداخل پورت‌ها را بررسی کنید. با Ctrl+C انتظار را متوقف کنید. فایل‌های نیمه‌کاره را بررسی و به محل امن منتقل کنید و دوباره از ایران شروع کنید. کد و فایل تنظیمات را منتشر نکنید.

## روش‌های آزمایشی QUIC و TCP + TLS 1.3

هر دو سرور را به‌روز کنید. برای تغییر پروتکل ابتدا رابط قبلی را متوقف کنید و از پوشهٔ خصوصی جدید روی هر طرف دوباره جفت‌سازی کنید. تنظیمات قبلی تغییر نمی‌کند. سرور خارج پروتکل را از طریق جفت‌سازی دریافت می‌کند. فایل JSON این دو حالت را با wg-quick اجرا نکنید.

نصاب کتابخانهٔ aioquic را از PyPI در محیط مجزا نصب می‌کند. این دو حالت به systemd و دستگاه TUN لینوکس با دسترسی مدیریت شبکه نیاز دارند. از پوشهٔ تنظیمات ابتدا روی ایران و سپس روی خارج `sudo arax` را اجرا کنید. در گزینهٔ ۰۳ عدد ۲ را بزنید. با ۰۵ تست کنید و برای توقف در ۰۳ عدد ۳ را بزنید. سرویس بعد از ریبوت خودکار شروع نمی‌شود. گزارش خطا با `sudo journalctl -u arax-transport -n 20` قابل مشاهده است.

این دو حالت ترافیک IPv4 را بین دو آدرس خصوصی روی یک جریان قابل‌اعتماد منتقل می‌کنند. سرور خارج به گواهی دریافتی در جفت‌سازی اعتماد می‌کند و داخل ارتباط رمزنگاری‌شده یک رمز تصادفی مجزا ارائه می‌دهد. فایل‌ها را خصوصی نگه دارید. پیش از انقضای گواهی ۳۶۵ روزه دوباره جفت‌سازی کنید. انتقال پورت عمومی خودکار نیست.

## فعال‌سازی و تست وایرگارد

ابتدا فایل‌ها را بررسی کنید. آدرس ایران `10.77.0.1` و آدرس خارج `10.77.0.2` نباید با شبکهٔ فعلی تداخل داشته باشند. فقط مسیر اختصاصی طرف مقابل اضافه می‌شود. روی هر دو سرور از پوشهٔ خصوصی اجرا کنید.

</div>

```sh
sudo wg-quick up "$PWD/arax.conf"
sudo wg show arax
```

<div dir="rtl">

از سرور خارج `ping -c 3 10.77.0.1` بگیرید. در خروجی `sudo wg show arax` زمان آخرین handshake را ببینید. اگر ارتباط برقرار نشده دسترسی UDP را بررسی کنید. اگر ارتباط برقرار است و پینگ جواب نمی‌دهد مسیرها و قوانین ICMP را چک کنید.

اینباند واقعی را جداگانه تست کنید. وایرگارد TCP و UDP را حمل می‌کند. سرویسی که فقط روی localhost گوش می‌دهد از آدرس تونل قابل دسترسی نیست. آدرس سرویس، فایروال، مسیر برگشت و MTU را بررسی کنید. برای اینباند عمومی انتقال پورت جداگانه لازم است. وایرگارد IP دو سرور را مخفی نمی‌کند.

برای توقف روی هر دو سرور `sudo wg-quick down "$PWD/arax.conf"` و برای حذف برنامه `sudo rm /usr/local/bin/arax` را اجرا کنید. کلیدهای قدیمی و قوانین بلااستفادهٔ فایروال را جمع‌آوری کنید. تست محلی جفت‌سازی با Cargo از پوشهٔ سورس با `cargo build && python3 tests/pair.py` اجرا می‌شود.

</div>
