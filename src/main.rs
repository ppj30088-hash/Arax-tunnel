use std::process::Stdio;
use std::{
    io::{self, Write},
    net::{IpAddr, UdpSocket},
    process::Command,
};

fn ask(label: &str) -> io::Result<String> {
    print!("{label} ");
    io::stdout().flush()?;
    let mut s = String::new();
    if io::stdin().read_line(&mut s)? == 0 {
        return Err(io::ErrorKind::UnexpectedEof.into());
    }
    Ok(s.trim().to_owned())
}
fn ip() -> io::Result<IpAddr> {
    if let Ok(o) = Command::new("curl")
        .args(["-q", "-fsS", "--max-time", "4", "https://api.ipify.org"])
        .output()
    {
        if o.status.success() {
            if let Ok(a) = String::from_utf8_lossy(&o.stdout).trim().parse::<IpAddr>() {
                if ask(&format!("Is {a} the reachable IP of this server? [y/N]"))?
                    .eq_ignore_ascii_case("y")
                {
                    return Ok(a);
                }
            }
        }
    }
    loop {
        if let Ok(a) = ask("Enter server IPv4 or IPv6:")?.parse::<IpAddr>() {
            if !a.is_unspecified() && !a.is_multicast() {
                return Ok(a);
            }
        }
        eprintln!("Invalid IP")
    }
}
fn menu() {
    let up = std::path::Path::new("/sys/class/net/arax").exists();
    let status = if up {
        "Interface present"
    } else if std::path::Path::new("arax.conf").is_file() {
        "Configured / down"
    } else {
        "No local config"
    };
    println!(
        "
    █████╗ ██████╗  █████╗ ██╗  ██╗
   ██╔══██╗██╔══██╗██╔══██╗╚██╗██╔╝
   ███████║██████╔╝███████║ ╚███╔╝
   ██╔══██║██╔══██╗██╔══██║ ██╔██╗
   ██║  ██║██║  ██║██║  ██║██╔╝ ██╗
   ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝
   ARAX TUNNEL   /   MAIN MENU
   ─────────────────────────────────────
   Status   {status}
   Tunnels  {} local interface(s)
   ─────────────────────────────────────
   [01] Iran
   [02] Kharej
   [03] Tunnel Management
   [04] Port Management      View only
   [05] Connection Test
   [06] Speed Test
   [07] Live Monitor
   [08] Backup & Restore
   [09] Logs                 Kernel
   [10] Update & Rollback    Update guide
   [11] Uninstall            Guide

   [00] Exit
   ─────────────────────────────────────",
        u8::from(up)
    );
}

fn main() -> io::Result<()> {
    loop {
        menu();
        let selection = ask("Select:")?;
        let choice = match selection.parse::<u8>() {
            Ok(n @ 0..=11) => n,
            _ => {
                eprintln!("Select 00 to 11.");
                continue;
            }
        };
        let interactive = Command::new("/usr/bin/test")
            .args(["-t", "0"])
            .status()?
            .success();
        if choice >= 3 {
            let mut action = Command::new("python3");
            action.args(["-I", "-c", include_str!("menu.py"), &choice.to_string()]);
            if interactive {
                action.status()?;
            } else {
                let mut child = action.stdin(Stdio::piped()).spawn()?;
                if matches!(choice, 3 | 6 | 8) {
                    let answer = ask("Submenu choice (0 to go back):")?;
                    let _ = writeln!(child.stdin.take().unwrap(), "{answer}");
                }
                child.wait()?;
            }
            if interactive {
                ask("Press Enter to return...")?;
            }
            continue;
        }
        let mut cmd = Command::new("python3");
        cmd.args(["-I", "-c", include_str!("pair.py")]);
        match choice {
            0 => return Ok(()),
            1 => {
                let a = ip()?;
                let p = loop {
                    if let Ok(p) = ask("Tunnel port (1–65535):")?.parse::<u16>() {
                        if p > 0 {
                            break p;
                        }
                    }
                    eprintln!("Invalid port")
                };
                let protocol = match ask(
                    "Protocol\n[1] WireGuard [Recommended]\n[2] QUIC (preview)\n[3] TCP + TLS 1.3 (preview)\n[0] Back\nSelect [1]:"
                )?.as_str() {
                    "" | "1" => "wg",
                    "2" => "quic",
                    "3" => "tls",
                    "0" => continue,
                    _ => { eprintln!("Select 0 to 3."); continue; }
                };
                let profile = match ask(
                    "[1] Medium   [2] High [Recommended]   [3] Max (draft preference only):",
                )?
                .as_str()
                {
                    "1" => "Medium",
                    "2" | "" => "High",
                    "3" => "Max",
                    _ => continue,
                };
                let host = if a.is_ipv4() { "0.0.0.0" } else { "::" };
                if protocol != "tls" {
                    if let Err(e) = UdpSocket::bind((host, p)) {
                        eprintln!("UDP bind failed: {e}");
                        continue;
                    }
                }
                cmd.args(["iran", &a.to_string(), &p.to_string(), profile, protocol]);
            }
            2 => {
                cmd.arg("kharej");
            }
            _ => continue,
        }
        let status =
            if cmd.get_args().last() == Some(std::ffi::OsStr::new("kharej")) && !interactive {
                let code = ask("Pairing code:")?;
                let mut child = cmd.stdin(Stdio::piped()).spawn()?;
                let _ = writeln!(child.stdin.take().unwrap(), "{code}");
                child.wait()?
            } else {
                cmd.status()?
            };
        if status.success() {
            println!("Saved arax.conf. Use option 03 to manage the interface.");
            if interactive {
                ask("Press Enter to return...")?;
                continue;
            }
            return Ok(());
        }
        eprintln!("Setup failed. Check both hosts before retrying.");
    }
}
