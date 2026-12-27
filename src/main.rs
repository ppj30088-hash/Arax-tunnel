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
fn main() -> io::Result<()> {
    loop {
        println!("\nARAX   |   WireGuard setup\n[1] Iran\n[2] Kharej\n[0] Exit");
        let mut cmd = Command::new("python3");
        cmd.args(["-I", "-c", include_str!("pair.py")]);
        match ask("Select:")?.as_str() {
            "0" => return Ok(()),
            "1" => {
                let a = ip()?;
                let p = loop {
                    if let Ok(p) = ask("Tunnel port (1–65535):")?.parse::<u16>() {
                        if p > 0 {
                            break p;
                        }
                    }
                    eprintln!("Invalid port")
                };
                if !matches!(
                    ask("[1] WireGuard [Recommended]  [0] Back:")?.as_str(),
                    "" | "1"
                ) {
                    continue;
                }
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
                if let Err(e) = UdpSocket::bind((host, p)) {
                    eprintln!("UDP bind failed: {e}");
                    continue;
                }
                cmd.args(["iran", &a.to_string(), &p.to_string(), profile]);
            }
            "2" => {
                cmd.arg("kharej");
            }
            _ => continue,
        }
        let status = if cmd.get_args().last() == Some(std::ffi::OsStr::new("kharej"))
            && !Command::new("/usr/bin/test")
                .args(["-t", "0"])
                .status()?
                .success()
        {
            let code = ask("Pairing code:")?;
            let mut child = cmd.stdin(Stdio::piped()).spawn()?;
            let _ = writeln!(child.stdin.take().unwrap(), "{code}");
            child.wait()?
        } else {
            cmd.status()?
        };
        if status.success() {
            println!("Saved arax.conf. Interface is still down. See README for activation.");
            return Ok(());
        }
        eprintln!("Setup failed. Check both hosts before retrying.");
    }
}
