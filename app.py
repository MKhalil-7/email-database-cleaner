from flask import Flask, render_template, request, send_file
import pandas as pd
import os
import dns.resolver
from email_validator import validate_email, EmailNotValidError

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)


def domain_exists(domain):
    try:
        dns.resolver.resolve(domain, "MX")
        return True
    except:
        return False


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/process", methods=["POST"])
def process():

    if "file" not in request.files:
        return "No file uploaded"

    file = request.files["file"]

    if file.filename == "":
        return "No file selected"

    filepath = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(filepath)

    if filepath.endswith(".csv"):
        df = pd.read_csv(filepath)
    else:
        df = pd.read_excel(filepath)

    if "email" not in df.columns:
        return "Your file must contain a column named: email"

    total = len(df)

    valid_emails = []
    invalid = 0

    for email in df["email"]:

        try:
            email = str(email).strip()

            validate_email(email, check_deliverability=False)

            domain = email.split("@")[1]

            if domain_exists(domain):
                valid_emails.append(email)
            else:
                invalid += 1

        except EmailNotValidError:
            invalid += 1
        except:
            invalid += 1

    before = len(valid_emails)

    clean = list(dict.fromkeys(valid_emails))

    duplicates = before - len(clean)

    clean_df = pd.DataFrame({"email": clean})

    output_file = os.path.join(OUTPUT_FOLDER, "clean_emails.csv")

    clean_df.to_csv(output_file, index=False)

    stats = {
        "total": total,
        "valid": len(clean),
        "invalid": invalid,
        "duplicates": duplicates,
    }

    return render_template("result.html", stats=stats)


@app.route("/download")
def download():
    return send_file(
        os.path.join(OUTPUT_FOLDER, "clean_emails.csv"),
        as_attachment=True
    )


if __name__ == "__main__":
    app.run(debug=True)