"""Istemcinin gercek IP adresi: giris siniri, denetim kaydi ve oturum satirlari bunu kullanir."""

from __future__ import annotations

from ipaddress import ip_address, ip_network

from starlette.requests import Request

# https://www.cloudflare.com/ips/ (okuma 2026-12-21). Liste eskirse yeni bir kenar adresi istemci sanilir:
# o kenardan gelenler giris sinirini paylasir, sahte adres kabul edilmez.
_CLOUDFLARE = [ip_network(n) for n in (
    "173.245.48.0/20", "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22", "141.101.64.0/18", "108.162.192.0/18",
    "190.93.240.0/20", "188.114.96.0/20", "197.234.240.0/22", "198.41.128.0/17", "162.158.0.0/15", "104.16.0.0/13",
    "104.24.0.0/14", "172.64.0.0/13", "131.0.72.0/22",
    "2400:cb00::/32", "2606:4700::/32", "2803:f800::/32", "2405:b500::/32", "2405:8100::/32", "2a06:98c0::/29",
    "2c0f:f248::/32",
)]
_PRIVATE = [ip_network(n) for n in ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "::1/128", "fc00::/7")]


def _within(host: str, networks: list) -> bool:
    try:
        ip = ip_address(host)
    except ValueError:
        return False
    return any(ip in net for net in networks)


def subscriber(ip: str) -> str:
    """Giris sinirinin anahtari: IPv6'da /64, cunku bir abone o araligin tamamini kullanabilir."""
    try:
        return str(ip_network(f"{ip}/64", strict=False)) if ip_address(ip).version == 6 else ip
    except ValueError:
        return ip


def client_ip(request: Request) -> str:
    """`X-Forwarded-For` SONDAN okunur: her vekil kendisine baglanani sona ekler, bastaki ogeleri istemci yazabilir.

    En cok iki bilinen adim atlanir: ayni sunucudaki ters vekil (ozel ag), sonra Cloudflare. Uygulamaya dogrudan
    baglanan genel adreste baslik hic okunmaz.
    """
    ip = request.client.host if request.client else ""
    hops = [h.strip() for h in ",".join(request.headers.getlist("X-Forwarded-For")).split(",") if h.strip()]
    for known in (_PRIVATE, _CLOUDFLARE):
        if hops and _within(ip, known):
            ip = hops.pop()
    return ip
