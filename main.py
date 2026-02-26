import sys
from solve_audio import solve


def main() -> None:
    default_sitekey = "MTPublic-KzqLY1cKH"
    default_hostname = "2captcha.com"

    sitekey = sys.argv[1] if len(sys.argv) > 1 else default_sitekey
    hostname = sys.argv[2] if len(sys.argv) > 2 else default_hostname
    proxy = sys.argv[3] if len(sys.argv) > 3 else ""

    print("=" * 60)
    print("MTCaptcha Audio Solver")
    print("=" * 60)
    print(f"Sitekey:  {sitekey}")
    print(f"Hostname: {hostname}")
    print(f"Proxy:    {proxy or '(none – direct connection)'}")
    print()

    try:
        token = solve(
            site_key=sitekey,
            hostname=hostname,
            proxy=proxy,
            max_retries=10,
        )
        print(f"\n{'=' * 60}")
        print(f"[DEBUG] Token: {token}")
    except Exception as exc:
        print(f"\n{'=' * 60}")
        print(f"[INFO] FAILED: {exc}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
