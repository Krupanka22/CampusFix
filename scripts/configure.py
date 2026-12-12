from pathlib import Path
import secrets

root = Path(__file__).resolve().parents[1]
path = root / ".env"
if not path.exists():
    path.write_text(
        "CAMPUSFIX_MODE=demo\nDJANGO_SECRET_KEY="
        + secrets.token_urlsafe(48)
        + "\nPOSTGRES_PASSWORD="
        + secrets.token_urlsafe(32)
        + "\n"
    )
else:
    # Repair an incomplete local configuration without replacing existing values.
    from dotenv import dotenv_values

    values = dotenv_values(path)
    if not values.get("DJANGO_SECRET_KEY"):
        with path.open("a", encoding="utf-8") as config:
            config.write("\nDJANGO_SECRET_KEY=" + secrets.token_urlsafe(48) + "\n")
