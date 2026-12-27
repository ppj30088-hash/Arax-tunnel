# Arax-tunnel

[راهنمای فارسی](#fa)

Early Linux preview for pairing two WireGuard peers. Rust runs the menu and embeds a Python TLS helper. Each machine generates its own WireGuard private key. This build writes configuration files only. It does not activate interfaces, forward service ports or change firewall rules.

## Install on both hosts

On Debian 12+ or Ubuntu 22.04+ run this command on each server with curl installed and root or sudo access. Review [get.sh](get.sh) and [install.sh](install.sh) before running.

```sh
curl -fsSL https://raw.githubusercontent.com/ppj30088-hash/Arax-tunnel/main/get.sh | sh
```

The installer downloads main, installs missing packages through APT, compiles locally and installs `/usr/local/bin/arax`. It may ask for your sudo password. No shell restart or Cargo setup is needed. It also refreshes an older Arax Cargo binary in ~/.local/bin when detected.

Run `arax` in a private directory on each server. The configuration is saved in the current directory and existing files are never overwritten.

## Pair

1. On the Iran host select **1 · Iran** first. Arax queries api.ipify.org over HTTPS for your public IP. This reveals the requesting IP to that service. Confirm with y only if the other host can reach that address. Otherwise enter IPv4 or IPv6 manually. There is no country check.
2. Enter an unused port. Allow the Kharej host to reach this number over TCP during setup and UDP for WireGuard. Forward both through NAT if necessary. Keep management access separate.
3. Choose **WireGuard** and a profile. Enter selects WireGuard and High. Medium, High and Max are saved preferences only. No speed tuning is applied yet.
4. Keep the menu open. Transfer the entire ARAX1 line privately through an authenticated channel. Anyone holding it can claim the peer slot. The temporary TLS listener binds all interfaces of the chosen address family for up to ten minutes and closes after one successful pairing.
5. On Kharej choose **2 · Kharej** and paste only the code. The client verifies the certificate fingerprint in the code before sending the token. Confirm both hosts saved arax.conf. Close the temporary TCP firewall rule.
6. If either side fails, check addresses, NAT, TCP and port conflicts. Stop the waiting process with Ctrl+C. Inspect any partial files and move them into private storage before restarting on both hosts. Never post codes or configurations.

## Activate and verify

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

این نسخهٔ آزمایشی لینوکس برای جفت‌سازی دو سرور وایرگارد است. منو با Rust نوشته شده و برای جفت‌سازی از Python و TLS استفاده می‌کند. کلید خصوصی هر سرور روی همان سرور ساخته می‌شود. در این نسخه فقط فایل تنظیمات ساخته می‌شود. فعال‌سازی رابط، انتقال پورت سرویس‌ها و تغییر فایروال خودکار نیست.

## نصب روی هر دو سرور

روی دبیان ۱۲ به بالا یا اوبونتو ۲۲٫۰۴ به بالا با دسترسی root یا sudo و ابزار curl، دستور زیر را روی هر دو سرور اجرا کنید. قبل از اجرا [get.sh](get.sh) و [install.sh](install.sh) را بررسی کنید.

</div>

```sh
curl -fsSL https://raw.githubusercontent.com/ppj30088-hash/Arax-tunnel/main/get.sh | sh
```

<div dir="rtl">

نصاب سورس شاخهٔ main را دریافت می‌کند، بسته‌های لازم را با APT نصب می‌کند و پس از کامپایل، دستور `/usr/local/bin/arax` را می‌سازد. ممکن است رمز sudo را بخواهد. نیازی به باز کردن دوبارهٔ ترمینال یا نصب دستی Cargo نیست. اگر نسخهٔ قبلی Arax با Cargo در مسیر محلی کاربر شناسایی شود، آن را هم به‌روز می‌کند.

در یک پوشهٔ خصوصی روی هر سرور دستور `arax` را بزنید. فایل تنظیمات در پوشهٔ فعلی ذخیره می‌شود. برنامه فایل موجود `arax.conf` را بازنویسی نمی‌کند.

## جفت‌سازی

۱. ابتدا روی سرور ایران گزینهٔ **Iran** را بزنید. برنامه IP عمومی را از طریق HTTPS از api.ipify.org می‌گیرد. این سرویس IP درخواست‌کننده را می‌بیند. اگر آدرس از سرور خارج قابل دسترسی است با `y` تأیید کنید. در غیر این صورت IPv4 یا IPv6 را دستی وارد کنید. برنامه کشور را تشخیص نمی‌دهد.

۲. یک پورت آزاد انتخاب کنید. از سمت سرور خارج دسترسی TCP به این شماره برای جفت‌سازی و UDP برای وایرگارد لازم است. در صورت وجود NAT هر دو را هدایت کنید. پورت مدیریت را جدا نگه دارید.

۳. وایرگارد و سپس حالت سرعت را انتخاب کنید. Enter به‌ترتیب WireGuard و High را انتخاب می‌کند. در این نسخه Medium و High و Max فقط ذخیره می‌شوند و هنوز روی سرعت اثری ندارند.

۴. منوی ایران را باز نگه دارید. تمام خطی را که با ARAX1 شروع می‌شود از کانالی امن و احرازهویت‌شده منتقل کنید. دارندهٔ کد می‌تواند سرور خود را جفت کند. برنامه روی همهٔ رابط‌های خانوادهٔ آدرس انتخاب‌شده حداکثر ده دقیقه منتظر می‌ماند و پس از یک جفت‌سازی موفق، پورت موقت TCP را می‌بندد.

۵. روی سرور خارج گزینهٔ **Kharej** را بزنید و فقط کد را وارد کنید. برنامه قبل از ارسال توکن اثر انگشت گواهی را با کد تطبیق می‌دهد. ذخیرهٔ فایل را روی هر دو سرور بررسی کنید و قانون موقت TCP را از فایروال بردارید.

۶. در صورت خطا، IP، تنظیمات NAT، دسترسی TCP و تداخل پورت‌ها را بررسی کنید. با Ctrl+C انتظار را متوقف کنید. فایل‌های نیمه‌کاره را بررسی و به محل امن منتقل کنید و دوباره از ایران شروع کنید. کد و فایل تنظیمات را منتشر نکنید.

## فعال‌سازی و تست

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
