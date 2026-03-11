from flask import Flask, jsonify, request, Response
from flask.json.provider import DefaultJSONProvider
import requests
from datetime import datetime

# ===== FIX UTF-8 JSON (Flask 3+) =====
class UTF8JSONProvider(DefaultJSONProvider):
    def dumps(self, obj, **kwargs):
        kwargs["ensure_ascii"] = False
        return super().dumps(obj, **kwargs)

app = Flask(__name__)
app.json = UTF8JSONProvider(app)

# ===== LEVELS Dictionary =====
LEVELS = {
    "1": 0, "2": 48, "3": 202, "4": 544, "5": 1012, "6": 1844, "7": 2792, "8": 3800,
    "9": 4870, "10": 6004, "11": 7192, "12": 8448, "13": 9776, "14": 11140, "15": 12566,
    "16": 14060, "17": 15610, "18": 17224, "19": 18902, "20": 20632, "21": 22424,
    "22": 24728, "23": 26192, "24": 28166, "25": 30200, "26": 32294, "27": 34448,
    "28": 37804, "29": 41174, "30": 44870, "31": 48852, "32": 53334, "33": 58566,
    "34": 64096, "35": 69994, "36": 76460, "37": 83108, "38": 91128, "39": 99322,
    "40": 108092, "41": 120144, "42": 133266, "43": 147472, "44": 162760, "45": 179126,
    "46": 196572, "47": 215368, "48": 235516, "49": 257010, "50": 279860, "51": 304056,
    "52": 348318, "53": 394982, "54": 444044, "55": 495508, "56": 549364, "57": 633756,
    "58": 721744, "59": 813336, "60": 908522, "61": 1041438, "62": 1180352, "63": 1325256,
    "64": 1476184, "65": 1634300, "66": 1840946, "67": 2056594, "68": 2281242, "69": 2514880,
    "70": 2757530, "71": 3059506, "72": 3372284, "73": 3699456, "74": 4041030, "75": 4397020,
    "76": 4829104, "77": 5282204, "78": 5756304, "79": 6251404, "80": 6767504, "81": 7381324,
    "82": 8043154, "83": 8752952, "84": 9510808, "85": 10316638, "86": 11277190, "87": 12360748,
    "88": 13360304, "89": 14482858, "90": 15659418, "91": 17026708, "92": 18453688, "93": 19941280,
    "94": 21488570, "95": 23095858, "96": 24763138, "97": 26490138, "98": 28277708, "99": 30124996,
    "100": 32032284,
}

def get_exp_for_level(level):
    try:
        return LEVELS.get(str(int(level)), 0)
    except:
        return 0


def calculate_level_progress(current_exp, current_level):
    try:
        current_level = int(current_level)

        if current_level >= 100:
            return {
                "current_level": 100,
                "current_exp": current_exp,
                "exp_for_current_level": LEVELS["100"],
                "exp_for_next_level": LEVELS["100"],
                "exp_needed": 0,
                "exp_needed_for_100": 0,
                "progress_percentage": 100
            }

        exp_current = get_exp_for_level(current_level)
        exp_next = get_exp_for_level(current_level + 1)
        exp_100 = get_exp_for_level(100)

        exp_needed = exp_next - current_exp
        exp_needed_for_100 = exp_100 - current_exp

        exp_in_level = current_exp - exp_current
        exp_range = exp_next - exp_current

        progress = (exp_in_level / exp_range * 100) if exp_range > 0 else 0
        progress = min(100, max(0, progress))

        return {
            "current_level": current_level,
            "current_exp": current_exp,
            "exp_for_current_level": exp_current,
            "exp_for_next_level": exp_next,
            "exp_needed": exp_needed,
            "exp_needed_for_100": exp_needed_for_100,
            "progress_percentage": round(progress, 1)
        }

    except Exception as e:
        print("Progress error:", e)
        return None


def fetch_player_info(uid):
    try:
        api = f"https://tmk-all-info.vercel.app/info/{uid}"
        r = requests.get(api, timeout=20)

        if r.status_code != 200:
            return {"success": False, "message": f"API lỗi {r.status_code}"}

        data = r.json()

        if not data or "basic_info" not in data:
            return {"success": False, "message": "Thiếu dữ liệu basic_info"}

        return {"success": True, "data": data}

    except requests.Timeout:
        return {"success": False, "message": "API timeout"}
    except Exception as e:
        return {"success": False, "message": str(e)}


@app.route("/")
def home():
    return jsonify({
        "success": True,
        "message": "Free Fire Level Info API",
        "endpoints": {
            "/level/<uid>": "Lấy thông tin level & tiến độ của người chơi",
            "/levels": "Lấy danh sách EXP yêu cầu tất cả các level",
            "/level/<level>/exp": "Lấy EXP cần để đạt level cụ thể (1-100)"
        },
        "examples": {
            "player_level": "/level/231316225",
            "all_levels": "/levels",
            "level_exp": "/level/75/exp"
        },
        "note": "Dữ liệu từ https://luanori.com/Info"
    })


@app.route("/level/<uid>")
def get_level_info(uid):

    player = fetch_player_info(uid)

    if not player["success"]:
        return jsonify({
            "success": False,
            "uid": uid,
            "message": player["message"]
        })

    data = player["data"]
    basic = data.get("basic_info", {})

    nickname = basic.get("nickname", "Unknown")
    level = basic.get("level", 0)
    exp = basic.get("exp", 0)

    progress = calculate_level_progress(exp, level)

    if not progress:
        return jsonify({
            "success": False,
            "uid": uid,
            "nickname": nickname,
            "message": "Không thể tính progress"
        })

    return jsonify({
        "success": True,
        "uid": uid,
        "nickname": nickname,
        "current_level": progress["current_level"],
        "current_exp": progress["current_exp"],
        "exp_for_current_level": progress["exp_for_current_level"],
        "exp_for_next_level": progress["exp_for_next_level"],
        "exp_needed_to_next": progress["exp_needed"],
        "exp_needed_to_100": progress["exp_needed_for_100"],
        "progress_percentage": progress["progress_percentage"],
        "level_100_exp": LEVELS["100"]
    })


@app.route("/levels")
def get_all_levels():

    def format_num(n):
        return "{:,}".format(n).replace(",", ".")

    return jsonify({
        "success": True,
        "total_levels": 100,
        "level_100_exp": LEVELS["100"],
        "levels": LEVELS,
        "formatted_levels": {k: format_num(v) for k, v in LEVELS.items()}
    })


@app.route("/level/<level>/exp")
def get_level_exp(level):

    try:
        level = int(level)

        if level < 1 or level > 100:
            return jsonify({
                "success": False,
                "message": "Level phải từ 1 đến 100"
            })

        exp = get_exp_for_level(level)

        return jsonify({
            "success": True,
            "level": level,
            "exp_required": exp,
            "formatted_exp": "{:,}".format(exp).replace(",", ".")
        })

    except:
        return jsonify({
            "success": False,
            "message": "Level không hợp lệ"
        })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)