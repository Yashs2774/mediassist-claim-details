import streamlit as st
import requests
import csv
import time
import io
from datetime import datetime

st.set_page_config(page_title="Claim Status Checker", page_icon="🏥", layout="centered")

st.markdown("""
    <style>
        .stApp { background-color: #f4f6fb; }
        h1 { color: #1a237e; }
        .stButton > button {
            background-color: #1a237e;
            color: white;
            border-radius: 8px;
            padding: 0.5rem 2rem;
            font-size: 1rem;
            border: none;
        }
        .stButton > button:hover { background-color: #283593; }
        .log-box {
            background: #1e1e2e;
            color: #a6e3a1;
            font-family: monospace;
            font-size: 0.8rem;
            padding: 1rem;
            border-radius: 8px;
            height: 250px;
            overflow-y: auto;
        }
    </style>
""", unsafe_allow_html=True)

st.title("🏥 Claim Status Checker")
st.caption("Upload your CSV with `claimId`, `employeeId`, `doa`, `benefName` columns and fetch claim statuses automatically.")

URL = "https://newmaven-maliteclaim.mediassist.in/user/identify"

HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Origin": "https://mediassisttpa.in",
    "Referer": "https://mediassisttpa.in/",
    "User-Agent": "Mozilla/5.0"
}


def normalize_claim_id(claim_id):
    try:
        return str(int(float(claim_id)))
    except:
        return claim_id.strip()


def normalize_date(doa):
    for fmt in ("%d/%m/%y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(doa.strip(), fmt).strftime("%Y-%m-%d")
        except:
            continue
    return doa


def clean_row(row):
    row = {k.strip(): (v.strip() if v else "") for k, v in row.items()}
    if not row or all(v == "" for v in row.values()):
        return None
    claim_id = row.get("claimId")
    if not claim_id:
        return None
    return {
        "claimId": normalize_claim_id(claim_id),
        "employeeId": row.get("employeeId", ""),
        "doa": normalize_date(row.get("doa", "")),
        "benefName": row.get("benefName", "")
    }


def fetch_claim(session, row):
    try:
        payload = {
            "loginMobile": "",
            "loginEmail": "",
            "isEcardRequest": False,
            "isClaimRequest": True,
            "isIntimationRequest": False,
            "claimId": int(row["claimId"]),
            "doa": row["doa"],
            "employeeId": row["employeeId"],
            "benefName": row.get("benefName", ""),
            "platform": "Desktop"
        }

        res = session.post(URL, json=payload, headers=HEADERS, timeout=10)

        if res.status_code in [200, 201]:
            data = res.json()
            if data.get("isSuccess") and data.get("claimList"):
                claim = data["claimList"][0]
                return {
                    "claimStatus": claim.get("claimStatus", ""),
                    "claimAmount": claim.get("claimAmount", ""),
                    "claimedOn": claim.get("claimedOn", ""),
                    "error": ""
                }

        return {"claimStatus": "", "claimAmount": "", "claimedOn": "", "error": f"HTTP {res.status_code}"}

    except Exception as e:
        return {"claimStatus": "", "claimAmount": "", "claimedOn": "", "error": str(e)}


# --- Upload ---
uploaded_file = st.file_uploader("📂 Upload CSV", type=["csv"])

if uploaded_file:
    content = uploaded_file.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(content))
    rows = list(reader)
    fieldnames = reader.fieldnames

    st.success(f"✅ {len(rows)} rows loaded")
    st.dataframe(rows[:5], use_container_width=True)

    if st.button("🚀 Start Processing"):
        log_placeholder = st.empty()
        progress_bar = st.progress(0)
        status_text = st.empty()

        logs = []
        output_rows = []
        out_fieldnames = fieldnames + ["claimStatus", "claimAmount", "claimedOn", "error"]

        session = requests.Session()
        session.get("https://mediassisttpa.in")

        total = len(rows)

        for i, row in enumerate(rows):
            cleaned = clean_row(row)

            if not cleaned:
                logs.append(f"⚠️ Row {i+1} skipped (invalid data)")
                log_placeholder.markdown(f"<div class='log-box'>{'<br>'.join(logs[-20:])}</div>", unsafe_allow_html=True)
                continue

            logs.append(f"➡️ [{i+1}/{total}] Claim ID: {cleaned['claimId']} ...")
            log_placeholder.markdown(f"<div class='log-box'>{'<br>'.join(logs[-20:])}</div>", unsafe_allow_html=True)

            result = fetch_claim(session, cleaned)
            row.update(result)
            output_rows.append(row)

            status = result['claimStatus'] or result['error']
            logs.append(f"{'✅' if not result['error'] else '❌'} [{i+1}/{total}] {cleaned['claimId']} → {status}")
            log_placeholder.markdown(f"<div class='log-box'>{'<br>'.join(logs[-20:])}</div>", unsafe_allow_html=True)

            progress_bar.progress((i + 1) / total)
            status_text.caption(f"Processing {i+1} of {total}...")

            time.sleep(1)

        status_text.success("✅ All done!")

        # --- Output CSV ---
        out_buffer = io.StringIO()
        writer = csv.DictWriter(out_buffer, fieldnames=out_fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

        st.download_button(
            label="⬇️ Download output.csv",
            data=out_buffer.getvalue(),
            file_name="output.csv",
            mime="text/csv"
        )
# import requests
# import csv
# import time
# from datetime import datetime

# INPUT_FILE = "input.csv"
# OUTPUT_FILE = "output.csv"

# URL = "https://newmaven-maliteclaim.mediassist.in/user/identify"

# HEADERS = {
#     "Content-Type": "application/json",
#     "Accept": "application/json",
#     "Origin": "https://mediassisttpa.in",
#     "Referer": "https://mediassisttpa.in/",
#     "User-Agent": "Mozilla/5.0"
# }


# # 🔥 Normalize claimId (handles scientific notation)
# def normalize_claim_id(claim_id):
#     try:
#         return str(int(float(claim_id)))
#     except:
#         return claim_id.strip()


# # 🔥 Normalize date → YYYY-MM-DD
# def normalize_date(doa):
#     try:
#         return datetime.strptime(doa, "%d/%m/%y").strftime("%Y-%m-%d")
#     except:
#         return doa  # fallback


# # def clean_row(row):
# #     # remove spaces + null safety
# #     row = {k.strip(): (v.strip() if v else "") for k, v in row.items()}

# #     if not row or all(v == "" for v in row.values()):
# #         return None

# #     claim_id = row.get("claimId")
# #     employee_id = row.get("employeeId")
# #     doa = row.get("doa")

# #     if not claim_id:
# #         return None

# #     return {
# #         "claimId": normalize_claim_id(claim_id),
# #         "employeeId": employee_id,
# #         "doa": normalize_date(doa)
# #     }

# def clean_row(row):
#     row = {k.strip(): (v.strip() if v else "") for k, v in row.items()}

#     if not row or all(v == "" for v in row.values()):
#         return None

#     claim_id = row.get("claimId")
#     employee_id = row.get("employeeId", "")
#     doa = row.get("doa")
#     benef_name = row.get("benefName", "")  # ✅ ADD THIS

#     if not claim_id:
#         return None

#     return {
#         "claimId": normalize_claim_id(claim_id),
#         "employeeId": employee_id,
#         "doa": normalize_date(doa),
#         "benefName": benef_name  
#     }

# def fetch_claim(session, row):
#     try:
#         payload = {
#             "loginMobile": "",
#             "loginEmail": "",
#             "isEcardRequest": False,
#             "isClaimRequest": True,
#             "isIntimationRequest": False,
#             "claimId": int(row["claimId"]),
#             "doa": row["doa"],
#             "employeeId": row["employeeId"],
#             "platform": "Desktop",
#             "benefName": row.get("benefName", ""),
#         }

#         print(f"➡️ API CALL → Claim ID: {payload['claimId']}")

#         res = session.post(URL, json=payload, headers=HEADERS, timeout=10)

#         print(f"⬅️ RESPONSE ← {payload['claimId']} | Status: {res.status_code}")

#         if res.status_code in [200, 201]:
#             data = res.json()

#             if data.get("isSuccess") and data.get("claimList"):
#                 claim = data["claimList"][0]

#                 print(f"✅ SUCCESS → {payload['claimId']} | {claim.get('claimStatus')}")

#                 return {
#                     "claimStatus": claim.get("claimStatus"),
#                     "claimAmount": claim.get("claimAmount"),
#                     "claimedOn": claim.get("claimedOn"),
#                     "error": ""
#                 }

#         print(f"❌ FAILED → {payload['claimId']} | {res.text[:100]}")

#         return {
#             "claimStatus": "",
#             "claimAmount": "",
#             "claimedOn": "",
#             "error": f"HTTP {res.status_code}"
#         }

#     except Exception as e:
#         print(f"🔥 ERROR → {row.get('claimId')} | {str(e)}")

#         return {
#             "claimStatus": "",
#             "claimAmount": "",
#             "claimedOn": "",
#             "error": str(e)
#         }

# def main():
#     session = requests.Session()

#     # 🔥 get cookies (important for Cloudflare)
#     session.get("https://mediassisttpa.in")

#     with open(INPUT_FILE, newline="", encoding="utf-8-sig") as infile, \
#          open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as outfile:

#         reader = csv.DictReader(infile)

#         print("Headers detected:", reader.fieldnames)

#         fieldnames = reader.fieldnames + [
#             "claimStatus", "claimAmount", "claimedOn", "error"
#         ]

#         writer = csv.DictWriter(outfile, fieldnames=fieldnames)
#         writer.writeheader()

#         for i, row in enumerate(reader):
#             cleaned = clean_row(row)

#             if not cleaned:
#                 print(f"❌ Skipping row {i+1} (invalid data)")
#                 continue

#             print(f"✅ Processing row {i+1} | Claim ID: {cleaned['claimId']}")

#             result = fetch_claim(session, cleaned)

#             row.update(result)
#             writer.writerow(row)

#             time.sleep(1)  # prevent blocking

#     print("\n✅ Done! Output saved to output.csv")


# if __name__ == "__main__":
#     main()