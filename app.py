import os
import uuid
import json

from PIL import Image, ImageStat

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    jsonify
)

from flask_mysqldb import MySQL
from MySQLdb.cursors import DictCursor

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from werkzeug.utils import secure_filename

from config import Config


# ============================================================
# APPLICATION CONFIGURATION
# ============================================================

app = Flask(__name__)

app.config.from_object(Config)

mysql = MySQL(app)


# ============================================================
# FILE UPLOAD CONFIGURATION
# ============================================================

UPLOAD_FOLDER = os.path.join(
    "static",
    "uploads",
    "skin_images"
)

ALLOWED_EXTENSIONS = {
    "jpg",
    "jpeg",
    "png"
}

MAX_FILE_SIZE = 10 * 1024 * 1024

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

os.makedirs(
    UPLOAD_FOLDER,
    exist_ok=True
)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def allowed_file(filename):

    return (
        "." in filename
        and
        filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def get_score_level(score):

    score = int(score or 0)

    if score < 30:
        return "Low"

    if score < 55:
        return "Mild"

    if score < 75:
        return "Moderate"

    return "High"


def login_required():

    return "user_id" in session


# ============================================================
# SKINCARE GUIDANCE ENGINE
# ============================================================

def generate_skincare_guidance(
    acne_score,
    pigmentation_score,
    dryness_score,
    redness_score,
    overall_score
):

    ingredient_recommendations = []
    attention_points = []
    morning_routine = []
    night_routine = []
    safety_notes = []

    # --------------------------------------------------------
    # ATTENTION LEVEL
    # --------------------------------------------------------

    high_concerns = 0

    if acne_score >= 65:
        high_concerns += 1

    if pigmentation_score >= 65:
        high_concerns += 1

    if dryness_score >= 65:
        high_concerns += 1

    if redness_score >= 65:
        high_concerns += 1

    if overall_score >= 80 and high_concerns == 0:

        attention_level = "Low"

        attention_description = (
            "The prototype detected relatively low levels "
            "of the measured visible characteristics."
        )

    elif overall_score >= 60:

        attention_level = "Moderate"

        attention_description = (
            "Some visible characteristics may benefit "
            "from a simple and consistent skincare routine."
        )

    else:

        attention_level = "High"

        attention_description = (
            "Several visible characteristics were detected. "
            "Consider keeping your routine gentle and seeking "
            "professional advice if concerns persist."
        )

    # --------------------------------------------------------
    # ACNE
    # --------------------------------------------------------

    if acne_score >= 55:

        attention_points.append(
            "Acne-related or blemish-related characteristics "
            "may need attention."
        )

        ingredient_recommendations.append({
            "name": "Niacinamide",
            "category": "Barrier & oil-support ingredient",
            "reason": (
                "May help support the skin barrier and improve "
                "the appearance of uneven-looking skin."
            )
        })

        ingredient_recommendations.append({
            "name": "Azelaic Acid",
            "category": "Blemish & uneven-tone ingredient",
            "reason": (
                "Can be useful for blemish-prone skin and "
                "the appearance of post-blemish marks."
            )
        })

        night_routine.append(
            "Use a gentle cleanser followed by a simple moisturizer."
        )

    # --------------------------------------------------------
    # PIGMENTATION
    # --------------------------------------------------------

    if pigmentation_score >= 55:

        attention_points.append(
            "Uneven tone or pigmentation-related "
            "characteristics may need attention."
        )

        ingredient_recommendations.append({
            "name": "Niacinamide",
            "category": "Tone-support ingredient",
            "reason": (
                "May help improve the appearance of uneven "
                "skin tone and support the skin barrier."
            )
        })

        ingredient_recommendations.append({
            "name": "Azelaic Acid",
            "category": "Uneven-tone ingredient",
            "reason": (
                "May help with the appearance of "
                "post-blemish discoloration."
            )
        })

        ingredient_recommendations.append({
            "name": "Glycolic Acid",
            "category": "Chemical exfoliant",
            "reason": (
                "An exfoliating ingredient that may help "
                "improve the appearance of uneven texture "
                "and tone when tolerated."
            )
        })

        morning_routine.append(
            "Apply broad-spectrum sunscreen every morning."
        )

    # --------------------------------------------------------
    # DRYNESS
    # --------------------------------------------------------

    if dryness_score >= 55:

        attention_points.append(
            "The image characteristics suggest possible "
            "dryness or reduced skin-barrier comfort."
        )

        ingredient_recommendations.append({
            "name": "Hyaluronic Acid",
            "category": "Hydrating ingredient",
            "reason": (
                "Helps attract and retain water in the skin."
            )
        })

        ingredient_recommendations.append({
            "name": "Ceramides",
            "category": "Skin-barrier ingredient",
            "reason": (
                "Help support the skin barrier and reduce "
                "moisture loss."
            )
        })

        morning_routine.append(
            "Use a gentle moisturizer after cleansing."
        )

        night_routine.append(
            "Use a barrier-supporting moisturizer at night."
        )

    # --------------------------------------------------------
    # REDNESS
    # --------------------------------------------------------

    if redness_score >= 55:

        attention_points.append(
            "Visible redness-related characteristics "
            "may need attention."
        )

        ingredient_recommendations.append({
            "name": "Niacinamide",
            "category": "Barrier-support ingredient",
            "reason": (
                "May support the skin barrier and improve "
                "overall skin comfort."
            )
        })

        ingredient_recommendations.append({
            "name": "Ceramides",
            "category": "Barrier-support ingredient",
            "reason": (
                "Help support the skin barrier, especially "
                "when the skin feels dry or irritated."
            )
        })

        safety_notes.append(
            "Avoid harsh scrubs and strongly fragranced "
            "products if they appear to irritate your skin."
        )

    # --------------------------------------------------------
    # DEFAULT
    # --------------------------------------------------------

    if not attention_points:

        attention_points.append(
            "No major visible concern was identified "
            "by this prototype."
        )

    if not ingredient_recommendations:

        ingredient_recommendations.append({
            "name": "Niacinamide",
            "category": "General skin-support ingredient",
            "reason": (
                "A commonly used ingredient that can support "
                "the skin barrier and overall skin appearance."
            )
        })

    # --------------------------------------------------------
    # MORNING ROUTINE
    # --------------------------------------------------------

    if not morning_routine:

        morning_routine.append(
            "Cleanse gently and follow with a moisturizer "
            "appropriate for your skin."
        )

    if "broad-spectrum sunscreen" not in " ".join(
        morning_routine
    ).lower():

        morning_routine.append(
            "Finish with broad-spectrum sunscreen."
        )

    # --------------------------------------------------------
    # NIGHT ROUTINE
    # --------------------------------------------------------

    if not night_routine:

        night_routine.append(
            "Cleanse gently and apply a moisturizer."
        )

    # --------------------------------------------------------
    # SAFETY
    # --------------------------------------------------------

    safety_notes.append(
        "Introduce one new active ingredient at a time."
    )

    safety_notes.append(
        "Patch-test new skincare products before regular use."
    )

    safety_notes.append(
        "Do not combine several strong exfoliating or active "
        "products at once when starting a routine."
    )

    safety_notes.append(
        "Stop using a product if it causes significant "
        "burning, swelling or irritation."
    )

    # --------------------------------------------------------
    # REMOVE DUPLICATE INGREDIENTS
    # --------------------------------------------------------

    unique_ingredients = []

    seen_ingredients = set()

    for ingredient in ingredient_recommendations:

        name = ingredient["name"]

        if name not in seen_ingredients:

            seen_ingredients.add(name)

            unique_ingredients.append(
                ingredient
            )

    return {

        "attention_level": attention_level,

        "attention_description": attention_description,

        "attention_points": attention_points,

        "ingredient_recommendations": unique_ingredients,

        "morning_routine": morning_routine,

        "night_routine": night_routine,

        "safety_notes": safety_notes
    }


# ============================================================
# PROTOTYPE SKIN IMAGE ANALYSIS
# ============================================================

def analyze_skin_image(
    image_path,
    selected_concern=""
):

    try:

        image = Image.open(
            image_path
        ).convert("RGB")

        image.thumbnail(
            (500, 500)
        )

        stat = ImageStat.Stat(
            image
        )

        red = stat.mean[0]
        green = stat.mean[1]
        blue = stat.mean[2]

        brightness = (
            red + green + blue
        ) / 3

        # ----------------------------------------------------
        # REDNESS INDEX
        # ----------------------------------------------------

        redness_index = max(
            0,
            min(
                100,
                (
                    (
                        red - ((green + blue) / 2)
                    ) / 80
                ) * 100
            )
        )

        # ----------------------------------------------------
        # DARKNESS INDEX
        # ----------------------------------------------------

        darkness_index = max(
            0,
            min(
                100,
                (
                    (150 - brightness) / 150
                ) * 100
            )
        )

        # ----------------------------------------------------
        # BRIGHTNESS
        # ----------------------------------------------------

        brightness_score = max(
            0,
            min(
                100,
                brightness / 2.55
            )
        )

        # ----------------------------------------------------
        # ACNE
        # ----------------------------------------------------

        acne_score = int(
            min(
                100,
                (
                    redness_index * 0.65
                )
                +
                (
                    darkness_index * 0.15
                )
            )
        )

        # ----------------------------------------------------
        # PIGMENTATION
        # ----------------------------------------------------

        pigmentation_score = int(
            min(
                100,
                (
                    darkness_index * 0.75
                )
                +
                (
                    redness_index * 0.10
                )
            )
        )

        # ----------------------------------------------------
        # DRYNESS
        # ----------------------------------------------------

        dryness_score = int(
            min(
                100,
                max(
                    0,
                    65 - (
                        brightness_score * 0.35
                    )
                )
            )
        )

        # ----------------------------------------------------
        # REDNESS
        # ----------------------------------------------------

        redness_score = int(
            min(
                100,
                redness_index
            )
        )

        # ----------------------------------------------------
        # SKIN TONE
        # ----------------------------------------------------

        if brightness_score < 35:

            skin_type = "Deep / Dark Tone"

        elif brightness_score < 50:

            skin_type = "Medium-Dark Tone"

        elif brightness_score < 65:

            skin_type = "Medium Tone"

        elif brightness_score < 80:

            skin_type = "Light-Medium Tone"

        else:

            skin_type = "Light Tone"

        # ----------------------------------------------------
        # OVERALL SCORE
        # ----------------------------------------------------

        concern_average = (
            acne_score
            + pigmentation_score
            + dryness_score
            + redness_score
        ) / 4

        overall_score = int(
            max(
                0,
                min(
                    100,
                    100 - concern_average
                )
            )
        )

        # ----------------------------------------------------
        # SELECTED CONCERN
        # ----------------------------------------------------

        selected_concern_text = (
            selected_concern
            if selected_concern
            else "General Skin Health"
        )

        # ----------------------------------------------------
        # DETECTED CONCERNS
        # ----------------------------------------------------

        detected_concerns = []

        if acne_score >= 55:

            detected_concerns.append(
                "Possible acne-related redness"
            )

        if pigmentation_score >= 55:

            detected_concerns.append(
                "Possible pigmentation or uneven tone"
            )

        if dryness_score >= 55:

            detected_concerns.append(
                "Possible dryness"
            )

        if redness_score >= 55:

            detected_concerns.append(
                "Visible redness"
            )

        if not detected_concerns:

            detected_concerns.append(
                "No major visible concern detected by this prototype"
            )

        # ----------------------------------------------------
        # BASIC RECOMMENDATIONS
        # ----------------------------------------------------

        recommendations = []

        if acne_score >= 55:

            recommendations.append(
                "Use a gentle cleanser and avoid excessive "
                "touching or picking."
            )

        if pigmentation_score >= 55:

            recommendations.append(
                "Use broad-spectrum sunscreen regularly "
                "to help prevent worsening pigmentation."
            )

        if dryness_score >= 55:

            recommendations.append(
                "Consider using a gentle moisturizer "
                "to support the skin barrier."
            )

        if redness_score >= 55:

            recommendations.append(
                "Avoid harsh scrubs and strongly fragranced "
                "products if they irritate your skin."
            )

        if not recommendations:

            recommendations.append(
                "Maintain a gentle skincare routine "
                "and daily sun protection."
            )

        recommendations.append(
            "Patch-test new skincare products before "
            "applying them regularly."
        )

        # ----------------------------------------------------
        # ADVANCED GUIDANCE
        # ----------------------------------------------------

        guidance = generate_skincare_guidance(
            acne_score,
            pigmentation_score,
            dryness_score,
            redness_score,
            overall_score
        )

        return {

            "overall_score": overall_score,

            "skin_type": skin_type,

            "acne_score": acne_score,

            "pigmentation_score": pigmentation_score,

            "dryness_score": dryness_score,

            "redness_score": redness_score,

            "brightness_score": int(
                brightness_score
            ),

            "selected_concern": selected_concern_text,

            "detected_concerns": detected_concerns,

            "recommendations": recommendations,

            "attention_level": guidance[
                "attention_level"
            ],

            "attention_description": guidance[
                "attention_description"
            ],

            "attention_points": guidance[
                "attention_points"
            ],

            "ingredient_recommendations": guidance[
                "ingredient_recommendations"
            ],

            "morning_routine": guidance[
                "morning_routine"
            ],

            "night_routine": guidance[
                "night_routine"
            ],

            "safety_notes": guidance[
                "safety_notes"
            ]
        }

    except Exception as error:

        print(
            "SKIN ANALYSIS ERROR:",
            error
        )

        return None


# ============================================================
# SAVE ANALYSIS TO MYSQL
# ============================================================

def save_analysis_to_database(
    user_id,
    image_filename,
    skin_area,
    selected_concern,
    analysis_result
):

    cursor = mysql.connection.cursor()

    try:

        cursor.execute(
            """
            INSERT INTO skin_analyses
            (
                user_id,
                image_filename,
                skin_area,
                selected_concern,
                overall_score,
                acne_score,
                pigmentation_score,
                dryness_score,
                redness_score,
                brightness_score,
                skin_type,
                attention_level,
                detected_concerns,
                ingredient_recommendations,
                morning_routine,
                night_routine,
                safety_notes
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (

                user_id,

                image_filename,

                skin_area,

                selected_concern,

                analysis_result.get(
                    "overall_score",
                    0
                ),

                analysis_result.get(
                    "acne_score",
                    0
                ),

                analysis_result.get(
                    "pigmentation_score",
                    0
                ),

                analysis_result.get(
                    "dryness_score",
                    0
                ),

                analysis_result.get(
                    "redness_score",
                    0
                ),

                analysis_result.get(
                    "brightness_score",
                    0
                ),

                analysis_result.get(
                    "skin_type",
                    "Unknown"
                ),

                analysis_result.get(
                    "attention_level",
                    "Moderate"
                ),

                json.dumps(
                    analysis_result.get(
                        "detected_concerns",
                        []
                    )
                ),

                json.dumps(
                    analysis_result.get(
                        "ingredient_recommendations",
                        []
                    )
                ),

                json.dumps(
                    analysis_result.get(
                        "morning_routine",
                        []
                    )
                ),

                json.dumps(
                    analysis_result.get(
                        "night_routine",
                        []
                    )
                ),

                json.dumps(
                    analysis_result.get(
                        "safety_notes",
                        []
                    )
                )
            )
        )

        mysql.connection.commit()

        analysis_id = cursor.lastrowid

        return analysis_id

    except Exception as error:

        mysql.connection.rollback()

        print(
            "DATABASE SAVE ERROR:",
            error
        )

        return None

    finally:

        cursor.close()


# ============================================================
# CONVERT DATABASE ANALYSIS TO RESULT DICTIONARY
# ============================================================

def convert_database_analysis(row):

    if not row:
        return None

    def parse_json(value):

        if not value:
            return []

        if isinstance(value, list):
            return value

        try:
            return json.loads(value)

        except Exception:
            return []

    return {

        "id": row.get("id"),

        "overall_score": row.get(
            "overall_score",
            0
        ),

        "skin_type": row.get(
            "skin_type",
            "Unknown"
        ),

        "acne_score": row.get(
            "acne_score",
            0
        ),

        "pigmentation_score": row.get(
            "pigmentation_score",
            0
        ),

        "dryness_score": row.get(
            "dryness_score",
            0
        ),

        "redness_score": row.get(
            "redness_score",
            0
        ),

        "brightness_score": row.get(
            "brightness_score",
            0
        ),

        "selected_concern": row.get(
            "selected_concern",
            "General Skin Health"
        ),

        "detected_concerns": parse_json(
            row.get(
                "detected_concerns"
            )
        ),

        "ingredient_recommendations": parse_json(
            row.get(
                "ingredient_recommendations"
            )
        ),

        "morning_routine": parse_json(
            row.get(
                "morning_routine"
            )
        ),

        "night_routine": parse_json(
            row.get(
                "night_routine"
            )
        ),

        "safety_notes": parse_json(
            row.get(
                "safety_notes"
            )
        ),

        "attention_level": row.get(
            "attention_level",
            "Moderate"
        ),

        "attention_description": (
            "Some visible characteristics may benefit "
            "from a simple and consistent skincare routine."
        )
    }

# ============================================================
# SKINAI AI ASSISTANT
# ============================================================

def generate_chat_response(message, analysis_result):

    # ========================================================
    # CLEAN USER MESSAGE
    # ========================================================

    message = str(message or "").lower().strip()

    # ========================================================
    # NO ANALYSIS AVAILABLE
    # ========================================================

    if not analysis_result:
        return (
            "Please complete a skin analysis first so I can "
            "understand your skin results."
        )

    # ========================================================
    # GET ANALYSIS VALUES
    # ========================================================

    try:
        overall = int(analysis_result.get("overall_score", 0))
        acne = int(analysis_result.get("acne_score", 0))
        pigmentation = int(
            analysis_result.get("pigmentation_score", 0)
        )
        dryness = int(
            analysis_result.get("dryness_score", 0)
        )
        redness = int(
            analysis_result.get("redness_score", 0)
        )
    except (ValueError, TypeError):
        overall = 0
        acne = 0
        pigmentation = 0
        dryness = 0
        redness = 0

    skin_type = analysis_result.get(
        "skin_type",
        "Unknown"
    )

    attention = analysis_result.get(
        "attention_level",
        "Moderate"
    )

    concerns = analysis_result.get(
        "detected_concerns",
        []
    )

    ingredients = analysis_result.get(
        "ingredient_recommendations",
        []
    )

    morning = analysis_result.get(
        "morning_routine",
        []
    )

    night = analysis_result.get(
        "night_routine",
        []
    )

    # ========================================================
    # MAKE SURE LIST VALUES ARE ACTUALLY LISTS
    # ========================================================

    if not isinstance(concerns, list):
        concerns = []

    if not isinstance(ingredients, list):
        ingredients = []

    if not isinstance(morning, list):
        morning = []

    if not isinstance(night, list):
        night = []

    # ========================================================
    # HELPER - CONCERN LEVEL
    # ========================================================

    def level(score):

        if score < 30:
            return "Low"

        elif score < 55:
            return "Mild"

        elif score < 75:
            return "Moderate"

        return "High"

    # ========================================================
    # HELPER - GET INGREDIENT NAMES
    # ========================================================

    def get_ingredient_names():

        names = []

        for item in ingredients:

            if isinstance(item, dict):

                name = item.get("name")

                if name:
                    names.append(str(name))

            elif isinstance(item, str):

                names.append(item)

        return names

    # ========================================================
    # HELPER - STRONGEST CONCERN
    # ========================================================

    def get_strongest_concern():

        scores = {
            "Acne": acne,
            "Pigmentation": pigmentation,
            "Dryness": dryness,
            "Redness": redness
        }

        strongest = max(
            scores,
            key=scores.get
        )

        return strongest, scores[strongest]

    # ========================================================
    # GREETING
    # ========================================================

    if message in [
        "hi",
        "hello",
        "hey",
        "hii",
        "hiii",
        "helo",
        "good morning",
        "good evening",
        "good afternoon"
    ]:

        return (
            "Hey! 👋 I'm your SkinAI Assistant.\n\n"

            "I've checked your latest skin analysis and "
            "can help you understand your results, concerns, "
            "ingredients and skincare routine.\n\n"

            "You can ask me:\n"
            "• How is my skin?\n"
            "• What is my skin score?\n"
            "• What is my biggest concern?\n"
            "• Why is my acne score high?\n"
            "• Why is my pigmentation score high?\n"
            "• What should I use for dryness?\n"
            "• What serum should I use?\n"
            "• Is niacinamide good for me?\n"
            "• What should I avoid?\n"
            "• Give me a morning routine.\n"
            "• Give me a night routine."
        )

    # ========================================================
    # HELP
    # ========================================================

    if any(x in message for x in [
        "help",
        "what can you do",
        "what can i ask",
        "questions"
    ]):

        return (
            "🤖 **SKINAI ASSISTANT**\n\n"

            "I can help you understand your current "
            "SkinAI analysis.\n\n"

            "Try asking:\n\n"

            "📊 **RESULTS**\n"
            "• What is my skin score?\n"
            "• How is my skin?\n"
            "• Give me my full analysis.\n"
            "• What is my biggest concern?\n\n"

            "🔍 **CONCERNS**\n"
            "• Why is my acne score high?\n"
            "• Do I have pigmentation?\n"
            "• Why is my skin dry?\n"
            "• Why is my skin red?\n\n"

            "🧴 **SKINCARE**\n"
            "• What should I use?\n"
            "• What serum should I use?\n"
            "• Is niacinamide useful?\n"
            "• Is azelaic acid useful?\n"
            "• What should I avoid?\n\n"

            "☀️ **ROUTINE**\n"
            "• Give me a morning routine.\n"
            "• Give me a night routine.\n"
            "• Give me my skincare routine."
        )

    # ========================================================
    # FULL SUMMARY
    # ========================================================

    if any(x in message for x in [
        "everything",
        "full analysis",
        "full result",
        "explain my result",
        "explain my analysis",
        "tell me about my skin",
        "what is wrong with my skin",
        "how is my skin",
        "skin condition",
        "skin health",
        "overall analysis",
        "summary",
        "complete analysis"
    ]):

        concern_text = (
            ", ".join(str(x) for x in concerns)
            if concerns
            else "No major concern detected"
        )

        strongest, strongest_score = get_strongest_concern()

        return (
            "🧴 **YOUR SKINAI SUMMARY**\n\n"

            f"💚 Overall Score: {overall}/100\n"
            f"⚠️ Attention Level: {attention}\n"
            f"🌿 Estimated Skin Tone: {skin_type}\n\n"

            "📊 **CONCERN INDICATORS**\n\n"

            f"🔴 Acne: {acne}/100 "
            f"({level(acne)})\n"

            f"🟤 Pigmentation: {pigmentation}/100 "
            f"({level(pigmentation)})\n"

            f"💧 Dryness: {dryness}/100 "
            f"({level(dryness)})\n"

            f"🌸 Redness: {redness}/100 "
            f"({level(redness)})\n\n"

            f"🔎 Strongest measured characteristic: "
            f"{strongest} ({strongest_score}/100)\n\n"

            f"Detected characteristics:\n"
            f"{concern_text}\n\n"

            "💡 These are experimental image-based "
            "indicators. They are not a medical diagnosis."
        )

    # ========================================================
    # BIGGEST CONCERN
    # ========================================================

    if any(x in message for x in [
        "biggest concern",
        "main concern",
        "strongest concern",
        "worst concern",
        "highest concern",
        "most serious concern",
        "primary concern"
    ]):

        strongest, strongest_score = get_strongest_concern()

        return (
            f"🔎 **YOUR BIGGEST MEASURED CONCERN**\n\n"

            f"{strongest}: {strongest_score}/100\n"
            f"Level: {level(strongest_score)}\n\n"

            "This is the highest of the four image-based "
            "indicators in your current analysis.\n\n"

            "⚠️ It does not mean that you medically have "
            "this condition."
        )

    # ========================================================
    # WHY OVERALL SCORE
    # ========================================================

    if (
        "why" in message
        and any(x in message for x in [
            "score",
            "overall",
            "rating"
        ])
    ):

        return (
            f"📊 **WHY YOUR SCORE IS {overall}/100**\n\n"

            "Your SkinAI score is calculated from the "
            "experimental image-based concern indicators.\n\n"

            f"Acne: {acne}/100\n"
            f"Pigmentation: {pigmentation}/100\n"
            f"Dryness: {dryness}/100\n"
            f"Redness: {redness}/100\n\n"

            "Factors such as lighting, camera quality, "
            "shadows and image quality can affect these "
            "measurements.\n\n"

            "Therefore, the score should be treated as a "
            "tracking/prototype indicator rather than a "
            "medical measurement."
        )

    # ========================================================
    # SCORE
    # ========================================================

    if any(x in message for x in [
        "score",
        "rating",
        "how good is my skin",
        "skin score",
        "overall score",
        "my score"
    ]):

        return (
            f"💚 **YOUR SKINAI SCORE**\n\n"

            f"Overall Score: {overall}/100\n"
            f"Attention Level: {attention}\n\n"

            "This score is generated from experimental "
            "image-based indicators and is not a medical "
            "measurement."
        )

    # ========================================================
    # WHY ACNE SCORE
    # ========================================================

    if (
        "why" in message
        and any(x in message for x in [
            "acne",
            "pimple",
            "pimples",
            "breakout",
            "breakouts",
            "blemish"
        ])
    ):

        return (
            f"🔴 **WHY YOUR ACNE INDICATOR IS {acne}/100**\n\n"

            "The prototype estimates this indicator mainly "
            "from image characteristics such as redness "
            "and darkness.\n\n"

            "Lighting, shadows, camera quality and image "
            "conditions can affect the result.\n\n"

            "So a high score does not confirm clinical acne.\n\n"

            "For blemish-prone skin, keep your routine "
            "gentle and simple."
        )

    # ========================================================
    # ACNE
    # ========================================================

    if any(x in message for x in [
        "acne",
        "pimple",
        "pimples",
        "breakout",
        "breakouts",
        "blemish"
    ]):

        if acne >= 55:

            return (
                f"🔴 **ACNE INDICATOR: {acne}/100**\n\n"

                f"Level: {level(acne)}\n\n"

                "Your image shows a stronger acne-related "
                "signal, but this does not diagnose acne.\n\n"

                "Ingredients you can learn about:\n"
                "• Niacinamide\n"
                "• Azelaic Acid\n\n"

                "Try to:\n"
                "• Avoid picking pimples\n"
                "• Avoid harsh physical scrubs\n"
                "• Keep your routine simple\n"
                "• Introduce active ingredients slowly\n\n"

                "If acne is painful, severe or persistent, "
                "consider seeing a dermatologist."
            )

        return (
            f"🔴 **ACNE INDICATOR: {acne}/100**\n\n"

            f"Level: {level(acne)}\n\n"

            "The prototype did not detect a strong "
            "acne-related image signal."
        )

    # ========================================================
    # WHY PIGMENTATION
    # ========================================================

    if (
        "why" in message
        and any(x in message for x in [
            "pigmentation",
            "dark spot",
            "dark spots",
            "dark mark",
            "dark marks",
            "uneven tone",
            "hyperpigmentation"
        ])
    ):

        return (
            f"🟤 **WHY YOUR PIGMENTATION INDICATOR "
            f"IS {pigmentation}/100**\n\n"

            "The prototype estimates this indicator using "
            "image brightness and color characteristics.\n\n"

            "Lighting and camera conditions can influence "
            "the result, so this does not confirm a medical "
            "pigmentation condition.\n\n"

            "For uneven-looking tone, commonly used skincare "
            "ingredients include Niacinamide and Azelaic "
            "Acid. Daily sunscreen is also important."
        )

    # ========================================================
    # PIGMENTATION
    # ========================================================

    if any(x in message for x in [
        "pigmentation",
        "dark spots",
        "dark spot",
        "dark marks",
        "dark mark",
        "uneven tone",
        "hyperpigmentation",
        "marks"
    ]):

        return (
            f"🟤 **PIGMENTATION INDICATOR: "
            f"{pigmentation}/100**\n\n"

            f"Level: {level(pigmentation)}\n\n"

            "Ingredients commonly used for uneven-looking "
            "tone include:\n\n"

            "• Niacinamide – supports the skin barrier\n"
            "• Azelaic Acid – commonly used for blemishes "
            "and uneven-looking tone\n"
            "• Glycolic Acid – exfoliates and can improve "
            "the appearance of texture\n\n"

            "☀️ Daily broad-spectrum sunscreen is especially "
            "important when pigmentation is a concern.\n\n"

            "Introduce active ingredients slowly."
        )

    # ========================================================
    # DRYNESS
    # ========================================================

    if any(x in message for x in [
        "dry",
        "dryness",
        "dehydrated",
        "dehydration",
        "hydration",
        "moisture"
    ]):

        return (
            f"💧 **DRYNESS INDICATOR: {dryness}/100**\n\n"

            f"Level: {level(dryness)}\n\n"

            "If your skin feels dry or tight, focus on "
            "supporting the skin barrier.\n\n"

            "Helpful ingredients include:\n"
            "• Hyaluronic Acid\n"
            "• Ceramides\n\n"

            "Use a gentle cleanser and moisturizer regularly."
        )

    # ========================================================
    # REDNESS
    # ========================================================

    if any(x in message for x in [
        "redness",
        "red skin",
        "red face",
        "irritation",
        "irritated",
        "burning"
    ]):

        return (
            f"🌸 **REDNESS INDICATOR: {redness}/100**\n\n"

            f"Level: {level(redness)}\n\n"

            "Image analysis cannot determine the cause "
            "of redness.\n\n"

            "Keep your routine gentle and avoid harsh "
            "scrubs or products that cause irritation.\n\n"

            "If redness is persistent, painful or worsening, "
            "consider consulting a dermatologist."
        )

    # ========================================================
    # SKIN TYPE / TONE
    # ========================================================

    if any(x in message for x in [
        "skin type",
        "skin tone",
        "what type of skin",
        "what is my tone"
    ]):

        return (
            f"🌿 **YOUR ESTIMATED SKIN TONE**\n\n"

            f"SkinAI estimates your skin tone as "
            f"{skin_type}.\n\n"

            "This estimate is based mainly on image "
            "brightness characteristics. It is not a "
            "clinical skin-type classification."
        )

    # ========================================================
    # NIACINAMIDE
    # ========================================================

    if "niacinamide" in message:

        return (
            "🧪 **NIACINAMIDE**\n\n"

            "Niacinamide is a form of vitamin B3 commonly "
            "used in skincare.\n\n"

            "It may help:\n"
            "• Support the skin barrier\n"
            "• Improve the appearance of uneven tone\n"
            "• Support blemish-prone skin\n"
            "• Reduce the appearance of excess oil\n\n"

            "It is commonly considered beginner-friendly, "
            "but patch-test first."
        )

    # ========================================================
    # AZELAIC ACID
    # ========================================================

    if "azelaic" in message:

        return (
            "🧪 **AZELAIC ACID**\n\n"

            "Azelaic Acid is commonly used for blemish-prone "
            "skin and uneven-looking tone.\n\n"

            "It may help with:\n"
            "• Blemishes\n"
            "• Post-blemish marks\n"
            "• Uneven-looking skin tone\n\n"

            "Start slowly because active ingredients can "
            "sometimes cause irritation."
        )

    # ========================================================
    # GLYCOLIC ACID
    # ========================================================

    if "glycolic" in message:

        return (
            "🧪 **GLYCOLIC ACID**\n\n"

            "Glycolic Acid is an AHA exfoliating ingredient.\n\n"

            "It can help improve the appearance of:\n"
            "• Uneven texture\n"
            "• Dull-looking skin\n"
            "• Uneven tone\n\n"

            "It can irritate sensitive skin, so avoid "
            "starting several strong active ingredients "
            "at the same time."
        )

    # ========================================================
    # HYALURONIC ACID
    # ========================================================

    if "hyaluronic" in message:

        return (
            "💧 **HYALURONIC ACID**\n\n"

            "Hyaluronic Acid is a hydrating ingredient "
            "that helps attract and retain water in the skin.\n\n"

            "It can be useful when skin feels dry or "
            "dehydrated."
        )

    # ========================================================
    # CERAMIDES
    # ========================================================

    if "ceramide" in message:

        return (
            "🛡️ **CERAMIDES**\n\n"

            "Ceramides are lipids that help support "
            "the skin barrier and reduce moisture loss.\n\n"

            "They can be especially useful when skin feels "
            "dry, tight or irritated."
        )

    # ========================================================
    # SERUM / PRODUCT RECOMMENDATION
    # ========================================================

    if any(x in message for x in [
        "serum",
        "serums",
        "product",
        "products",
        "what should i use",
        "what should i apply",
        "what can i use",
        "which ingredient",
        "what ingredient",
        "what should i buy"
    ]):

        names = get_ingredient_names()

        if names:

            return (
                "🧴 **BASED ON YOUR CURRENT ANALYSIS**\n\n"

                "Ingredients worth considering are:\n\n"

                +
                "\n".join(
                    f"• {name}"
                    for name in names
                )

                +

                "\n\n"
                "Don't start everything at once. "
                "Introduce one active ingredient at a time."
            )

        return (
            "🧴 **START WITH THE BASICS**\n\n"

            "• Gentle cleanser\n"
            "• Moisturizer\n"
            "• Broad-spectrum sunscreen\n\n"

            "You can consider active ingredients later "
            "if needed."
        )

    # ========================================================
    # MORNING ROUTINE
    # ========================================================

    if (
        "morning routine" in message
        or message == "morning"
        or "morning skincare" in message
    ):

        if not morning:

            return (
                "☀️ Your morning routine is not available "
                "in this analysis."
            )

        return (
            "☀️ **YOUR MORNING ROUTINE**\n\n"
            +
            "\n".join(
                f"{i + 1}. {item}"
                for i, item in enumerate(morning)
            )
        )

    # ========================================================
    # NIGHT ROUTINE
    # ========================================================

    if (
        "night routine" in message
        or message == "night"
        or "night skincare" in message
    ):

        if not night:

            return (
                "🌙 Your night routine is not available "
                "in this analysis."
            )

        return (
            "🌙 **YOUR NIGHT ROUTINE**\n\n"
            +
            "\n".join(
                f"{i + 1}. {item}"
                for i, item in enumerate(night)
            )
        )

    # ========================================================
    # GENERAL ROUTINE
    # ========================================================

    if any(x in message for x in [
        "routine",
        "skin care routine",
        "skincare routine",
        "daily routine"
    ]):

        morning_text = (
            "\n".join(
                f"{i + 1}. {item}"
                for i, item in enumerate(morning)
            )
            if morning
            else "Not available"
        )

        night_text = (
            "\n".join(
                f"{i + 1}. {item}"
                for i, item in enumerate(night)
            )
            if night
            else "Not available"
        )

        return (
            "☀️ **MORNING**\n\n"
            +
            morning_text
            +
            "\n\n🌙 **NIGHT**\n\n"
            +
            night_text
        )

    # ========================================================
    # SUNSCREEN
    # ========================================================

    if any(x in message for x in [
        "sunscreen",
        "spf",
        "sun protection",
        "sunblock"
    ]):

        return (
            "☀️ **SUNSCREEN**\n\n"

            "Sunscreen is an important part of a skincare "
            "routine.\n\n"

            "Use a broad-spectrum sunscreen regularly, "
            "especially if pigmentation or uneven tone "
            "is a concern.\n\n"

            "Reapply when appropriate, especially during "
            "extended outdoor exposure."
        )

    # ========================================================
    # WHAT TO AVOID
    # ========================================================

    if any(x in message for x in [
        "what should i avoid",
        "what should i not use",
        "what not to use",
        "avoid",
        "bad for my skin"
    ]):

        return (
            "⚠️ **THINGS TO AVOID**\n\n"

            "• Harsh physical scrubs\n"
            "• Picking or squeezing pimples\n"
            "• Introducing many active ingredients at once\n"
            "• Products that repeatedly cause burning "
            "or irritation\n\n"

            "Keep your routine simple while introducing "
            "new products."
        )

    # ========================================================
    # DERMATOLOGIST / MEDICAL
    # ========================================================

    if any(x in message for x in [
        "doctor",
        "dermatologist",
        "diagnosis",
        "diagnose",
        "disease",
        "infection",
        "medical",
        "serious",
        "treatment"
    ]):

        return (
            "🩺 **MEDICAL NOTE**\n\n"

            "SkinAI is an experimental image-analysis "
            "prototype. It cannot diagnose diseases or "
            "replace a dermatologist.\n\n"

            "Consider professional medical advice if you "
            "have persistent, painful, rapidly changing, "
            "severe or worsening skin symptoms."
        )

    # ========================================================
    # DEFAULT RESPONSE
    # ========================================================

    return (
        "I'm here to help with your SkinAI analysis 😊\n\n"

        "I didn't quite understand that question.\n\n"

        "Try asking:\n\n"

        "• What is my skin score?\n"
        "• How is my skin?\n"
        "• What is my biggest concern?\n"
        "• Why is my acne score high?\n"
        "• Why is my pigmentation score high?\n"
        "• What should I use?\n"
        "• What serum should I use?\n"
        "• Is niacinamide good for me?\n"
        "• What should I avoid?\n"
        "• Give me a morning routine.\n"
        "• Give me a night routine."
    )
# ============================================================
# HOME
# ============================================================

@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# ============================================================
# REGISTER
# ============================================================

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if request.method == "POST":

        full_name = request.form.get(
            "full_name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        if not full_name or not email or not password:

            flash(
                "Please fill in all required fields.",
                "error"
            )

            return redirect(
                url_for("register")
            )

        if password != confirm_password:

            flash(
                "Passwords do not match.",
                "error"
            )

            return redirect(
                url_for("register")
            )

        if len(password) < 6:

            flash(
                "Password must contain at least 6 characters.",
                "error"
            )

            return redirect(
                url_for("register")
            )

        cursor = mysql.connection.cursor(
            DictCursor
        )

        try:

            cursor.execute(
                """
                SELECT id
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            existing_user = cursor.fetchone()

            if existing_user:

                flash(
                    "An account with this email already exists.",
                    "error"
                )

                return redirect(
                    url_for("register")
                )

            hashed_password = generate_password_hash(
                password
            )

            cursor.execute(
                """
                INSERT INTO users
                (
                    full_name,
                    email,
                    password
                )
                VALUES
                (
                    %s,
                    %s,
                    %s
                )
                """,
                (
                    full_name,
                    email,
                    hashed_password
                )
            )

            mysql.connection.commit()

            flash(
                "Account created successfully. Please login.",
                "success"
            )

            return redirect(
                url_for("login")
            )

        except Exception as error:

            mysql.connection.rollback()

            print(
                "REGISTER ERROR:",
                error
            )

            flash(
                "Unable to create your account. Please try again.",
                "error"
            )

            return redirect(
                url_for("register")
            )

        finally:

            cursor.close()

    return render_template(
        "register.html"
    )


# ============================================================
# LOGIN
# ============================================================

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        if not email or not password:

            flash(
                "Please enter your email and password.",
                "error"
            )

            return redirect(
                url_for("login")
            )

        cursor = mysql.connection.cursor(
            DictCursor
        )

        try:

            cursor.execute(
                """
                SELECT
                    id,
                    full_name,
                    email,
                    password
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(
                user["password"],
                password
            ):

                session.clear()

                session["user_id"] = user["id"]

                session["user_name"] = user["full_name"]

                session["user_email"] = user["email"]

                flash(
                    "Login successful!",
                    "success"
                )

                return redirect(
                    url_for("dashboard")
                )

            flash(
                "Invalid email or password.",
                "error"
            )

            return redirect(
                url_for("login")
            )

        except Exception as error:

            print(
                "LOGIN ERROR:",
                error
            )

            flash(
                "Unable to login right now. Please try again.",
                "error"
            )

            return redirect(
                url_for("login")
            )

        finally:

            cursor.close()

    return render_template(
        "login.html"
    )


# ============================================================
# DASHBOARD
# ============================================================

@app.route("/dashboard")
def dashboard():

    if not login_required():

        flash(
            "Please login to access your dashboard.",
            "error"
        )

        return redirect(
            url_for("login")
        )

    cursor = mysql.connection.cursor(
        DictCursor
    )

    total_analyses = 0
    latest_analysis = None
    recent_analyses = []

    try:

        # ----------------------------------------------------
        # TOTAL ANALYSES
        # ----------------------------------------------------

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM skin_analyses
            WHERE user_id = %s
            """,
            (
                session["user_id"],
            )
        )

        count_result = cursor.fetchone()

        if count_result:

            total_analyses = int(
                count_result.get("total", 0)
            )


        # ----------------------------------------------------
        # LATEST ANALYSIS
        # ----------------------------------------------------

        cursor.execute(
            """
            SELECT
                id,
                image_filename,
                skin_area,
                selected_concern,
                overall_score,
                acne_score,
                pigmentation_score,
                dryness_score,
                redness_score,
                brightness_score,
                skin_type,
                attention_level,
                created_at
            FROM skin_analyses
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (
                session["user_id"],
            )
        )

        latest_analysis = cursor.fetchone()



        # ----------------------------------------------------
        # RECENT ANALYSES
        # ----------------------------------------------------

        cursor.execute(
            """
            SELECT
                id,
                image_filename,
                skin_area,
                selected_concern,
                overall_score,
                acne_score,
                pigmentation_score,
                dryness_score,
                redness_score,
                skin_type,
                attention_level,
                created_at
            FROM skin_analyses
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 5
            """,
            (
                session["user_id"],
            )
        )

        recent_analyses = cursor.fetchall()


    except Exception as error:

        print(
            "DASHBOARD DATABASE ERROR:",
            error
        )

        flash(
            "Unable to load dashboard data.",
            "error"
        )


    finally:

        cursor.close()


    # --------------------------------------------------------
    # DASHBOARD VALUES
    # --------------------------------------------------------

    skin_health_score = None
    last_analysis_date = None

    if latest_analysis:

        skin_health_score = latest_analysis.get(
            "overall_score"
        )

        last_analysis_date = latest_analysis.get(
            "created_at"
        )


    # --------------------------------------------------------
    # RENDER DASHBOARD
    # --------------------------------------------------------

    return render_template(
        "dashboard.html",

        user_name=session.get(
            "user_name"
        ),

        user_email=session.get(
            "user_email"
        ),

        total_analyses=total_analyses,

        latest_analysis=latest_analysis,

        recent_analyses=recent_analyses,

        skin_health_score=skin_health_score,

        last_analysis_date=last_analysis_date
    )

# ============================================================
# NEW SKIN ANALYSIS
# ============================================================

@app.route(
    "/analysis",
    methods=["GET", "POST"]
)
def analysis():

    if not login_required():

        flash(
            "Please login to use SkinAI.",
            "error"
        )

        return redirect(
            url_for("login")
        )

    if request.method == "GET":

        return render_template(
            "analysis.html",

            user_name=session.get(
                "user_name"
            ),

            user_email=session.get(
                "user_email"
            )
        )

    # --------------------------------------------------------
    # FORM DATA
    # --------------------------------------------------------

    skin_image = request.files.get(
        "skin_image"
    )

    skin_area = request.form.get(
        "skin_area",
        ""
    ).strip()

    concern = request.form.get(
        "concern",
        ""
    ).strip()

    notes = request.form.get(
        "notes",
        ""
    ).strip()

    # --------------------------------------------------------
    # IMAGE VALIDATION
    # --------------------------------------------------------

    if not skin_image:

        flash(
            "Please select a skin image.",
            "error"
        )

        return redirect(
            url_for("analysis")
        )

    if skin_image.filename == "":

        flash(
            "Please select an image.",
            "error"
        )

        return redirect(
            url_for("analysis")
        )

    if not allowed_file(
        skin_image.filename
    ):

        flash(
            "Only JPG, JPEG and PNG images are allowed.",
            "error"
        )

        return redirect(
            url_for("analysis")
        )

    # --------------------------------------------------------
    # SKIN AREA
    # --------------------------------------------------------

    if not skin_area:

        flash(
            "Please select the skin area.",
            "error"
        )

        return redirect(
            url_for("analysis")
        )

    # --------------------------------------------------------
    # FILE NAME
    # --------------------------------------------------------

    original_filename = secure_filename(
        skin_image.filename
    )

    if "." not in original_filename:

        flash(
            "Invalid image file.",
            "error"
        )

        return redirect(
            url_for("analysis")
        )

    extension = (
        original_filename
        .rsplit(".", 1)[1]
        .lower()
    )

    unique_filename = (
        str(uuid.uuid4())
        + "."
        + extension
    )

    file_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        unique_filename
    )

    # --------------------------------------------------------
    # SAVE IMAGE
    # --------------------------------------------------------

    try:

        skin_image.save(
            file_path
        )

    except Exception as error:

        print(
            "IMAGE UPLOAD ERROR:",
            error
        )

        flash(
            "Unable to upload the image. Please try again.",
            "error"
        )

        return redirect(
            url_for("analysis")
        )

    # --------------------------------------------------------
    # ANALYZE IMAGE
    # --------------------------------------------------------

    analysis_result = analyze_skin_image(
        file_path,
        concern
    )

    if not analysis_result:

        try:

            if os.path.exists(
                file_path
            ):

                os.remove(
                    file_path
                )

        except Exception:
            pass

        flash(
            "Unable to analyze the image. Please try another image.",
            "error"
        )

        return redirect(
            url_for("analysis")
        )

    # --------------------------------------------------------
    # SAVE RESULT TO DATABASE
    # --------------------------------------------------------

    analysis_id = save_analysis_to_database(

        user_id=session["user_id"],

        image_filename=unique_filename,

        skin_area=skin_area,

        selected_concern=concern,

        analysis_result=analysis_result
    )

    if not analysis_id:

        try:

            if os.path.exists(
                file_path
            ):

                os.remove(
                    file_path
                )

        except Exception:
            pass

        flash(
            "Analysis completed, but the result could not be saved.",
            "error"
        )

        return redirect(
            url_for("analysis")
        )

    # --------------------------------------------------------
    # STORE CURRENT ANALYSIS IN SESSION
    # --------------------------------------------------------

    session["analysis_id"] = analysis_id

    session["analysis_data"] = {

        "id": analysis_id,

        "image": unique_filename,

        "skin_area": skin_area,

        "concern": concern,

        "notes": notes
    }

    session["analysis_result"] = analysis_result

    session.modified = True

    flash(
        "Skin image analyzed and saved successfully!",
        "success"
    )

    return redirect(
        url_for(
            "results",
            analysis_id=analysis_id
        )
    )


# ============================================================
# RESULTS PAGE
# ============================================================

@app.route(
    "/results"
)
@app.route(
    "/results/<int:analysis_id>"
)
def results(analysis_id=None):

    if not login_required():

        flash(
            "Please login to view your results.",
            "error"
        )

        return redirect(
            url_for("login")
        )

    cursor = mysql.connection.cursor(
        DictCursor
    )

    analysis_data = None
    analysis_result = None

    try:

        # ----------------------------------------------------
        # SPECIFIC RESULT
        # ----------------------------------------------------

        if analysis_id:

            cursor.execute(
                """
                SELECT *
                FROM skin_analyses
                WHERE id = %s
                AND user_id = %s
                """,
                (
                    analysis_id,
                    session["user_id"]
                )
            )

            row = cursor.fetchone()

        # ----------------------------------------------------
        # CURRENT RESULT
        # ----------------------------------------------------

        else:

            current_id = session.get(
                "analysis_id"
            )

            if current_id:

                cursor.execute(
                    """
                    SELECT *
                    FROM skin_analyses
                    WHERE id = %s
                    AND user_id = %s
                    """,
                    (
                        current_id,
                        session["user_id"]
                    )
                )

                row = cursor.fetchone()

            else:

                cursor.execute(
                    """
                    SELECT *
                    FROM skin_analyses
                    WHERE user_id = %s
                    ORDER BY created_at DESC
                    LIMIT 1
                    """,
                    (
                        session["user_id"],
                    )
                )

                row = cursor.fetchone()

        if not row:

            flash(
                "No analysis result was found.",
                "error"
            )

            return redirect(
                url_for("analysis")
            )

        analysis_result = convert_database_analysis(
            row
        )

        analysis_data = {

            "id": row["id"],

            "image": row[
                "image_filename"
            ],

            "skin_area": row[
                "skin_area"
            ],

            "concern": row[
                "selected_concern"
            ],

            "notes": ""
        }

        # ----------------------------------------------------
        # UPDATE CURRENT SESSION RESULT
        # ----------------------------------------------------

        session["analysis_id"] = row["id"]

        session["analysis_data"] = analysis_data

        session["analysis_result"] = analysis_result

        session.modified = True

    except Exception as error:

        print(
            "RESULT DATABASE ERROR:",
            error
        )

        flash(
            "Unable to load your analysis result.",
            "error"
        )

        return redirect(
            url_for("dashboard")
        )

    finally:

        cursor.close()

    return render_template(
        "result.html",

        user_name=session.get(
            "user_name"
        ),

        user_email=session.get(
            "user_email"
        ),

        analysis_data=analysis_data,

        result=analysis_result
    )


# ============================================================
# ANALYSIS HISTORY PAGE
# ============================================================

@app.route("/history")
def history():

    if not login_required():

        flash(
            "Please login to view your analysis history.",
            "error"
        )

        return redirect(
            url_for("login")
        )

    cursor = mysql.connection.cursor(
        DictCursor
    )

    analyses = []

    try:

        cursor.execute(
            """
            SELECT
                id,
                image_filename,
                skin_area,
                selected_concern,
                overall_score,
                acne_score,
                pigmentation_score,
                dryness_score,
                redness_score,
                skin_type,
                attention_level,
                created_at
            FROM skin_analyses
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (
                session["user_id"],
            )
        )

        analyses = cursor.fetchall()

    except Exception as error:

        print(
            "HISTORY ERROR:",
            error
        )

        flash(
            "Unable to load analysis history.",
            "error"
        )

    finally:

        cursor.close()

    return render_template(
        "history.html",

        user_name=session.get(
            "user_name"
        ),

        user_email=session.get(
            "user_email"
        ),

        analyses=analyses
    )


# ============================================================
# ANALYSIS HISTORY API
# ============================================================

@app.route(
    "/analysis-history",
    methods=["GET"]
)
def analysis_history_api():

    if not login_required():

        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    cursor = mysql.connection.cursor(
        DictCursor
    )

    try:

        cursor.execute(
            """
            SELECT
                id,
                image_filename,
                skin_area,
                selected_concern,
                overall_score,
                acne_score,
                pigmentation_score,
                dryness_score,
                redness_score,
                brightness_score,
                skin_type,
                attention_level,
                created_at
            FROM skin_analyses
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (
                session["user_id"],
            )
        )

        analyses = cursor.fetchall()

        result = []

        for row in analyses:

            created_at = row.get(
                "created_at"
            )

            result.append({

                "id": row["id"],

                "image": row[
                    "image_filename"
                ],

                "skin_area": row[
                    "skin_area"
                ],

                "selected_concern": row[
                    "selected_concern"
                ],

                "overall_score": row[
                    "overall_score"
                ],

                "acne_score": row[
                    "acne_score"
                ],

                "pigmentation_score": row[
                    "pigmentation_score"
                ],

                "dryness_score": row[
                    "dryness_score"
                ],

                "redness_score": row[
                    "redness_score"
                ],

                "brightness_score": row[
                    "brightness_score"
                ],

                "skin_type": row[
                    "skin_type"
                ],

                "attention_level": row[
                    "attention_level"
                ],

                "created_at": (
                    created_at.strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )
                    if created_at
                    else None
                )
            })

        return jsonify({

            "success": True,

            "count": len(result),

            "analyses": result
        })

    except Exception as error:

        print(
            "HISTORY API ERROR:",
            error
        )

        return jsonify({

            "success": False,

            "message": (
                "Unable to retrieve analysis history."
            )
        }), 500

    finally:

        cursor.close()


# ============================================================
# DELETE ANALYSIS
# ============================================================

@app.route(
    "/delete-analysis/<int:analysis_id>",
    methods=["POST"]
)
def delete_analysis(analysis_id):

    if not login_required():

        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    cursor = mysql.connection.cursor(
        DictCursor
    )

    try:

        cursor.execute(
            """
            SELECT image_filename
            FROM skin_analyses
            WHERE id = %s
            AND user_id = %s
            """,
            (
                analysis_id,
                session["user_id"]
            )
        )

        analysis = cursor.fetchone()

        if not analysis:

            return jsonify({

                "success": False,

                "message": "Analysis not found."
            }), 404

        cursor.execute(
            """
            DELETE FROM skin_analyses
            WHERE id = %s
            AND user_id = %s
            """,
            (
                analysis_id,
                session["user_id"]
            )
        )

        mysql.connection.commit()

        # ----------------------------------------------------
        # DELETE IMAGE FILE
        # ----------------------------------------------------

        image_filename = analysis[
            "image_filename"
        ]

        image_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            image_filename
        )

        try:

            if os.path.exists(
                image_path
            ):

                os.remove(
                    image_path
                )

        except Exception as file_error:

            print(
                "IMAGE DELETE ERROR:",
                file_error
            )

        # ----------------------------------------------------
        # CLEAR CURRENT SESSION IF SAME RESULT
        # ----------------------------------------------------

        if session.get(
            "analysis_id"
        ) == analysis_id:

            session.pop(
                "analysis_id",
                None
            )

            session.pop(
                "analysis_data",
                None
            )

            session.pop(
                "analysis_result",
                None
            )

        return jsonify({

            "success": True,

            "message": "Analysis deleted successfully."
        })

    except Exception as error:

        mysql.connection.rollback()

        print(
            "DELETE ANALYSIS ERROR:",
            error
        )

        return jsonify({

            "success": False,

            "message": "Unable to delete analysis."
        }), 500

    finally:

        cursor.close()



    # ============================================================
# AI CHAT API
# ============================================================

@app.route("/chat", methods=["POST"])
def chat():

    print("\n==============================")
    print("SKINAI CHAT REQUEST RECEIVED")
    print("==============================")

    # --------------------------------------------------------
    # CHECK LOGIN
    # --------------------------------------------------------

    if not login_required():

        print("CHAT ERROR: User is not logged in")

        return jsonify({
            "success": False,
            "message": "Please login before using the SkinAI Assistant."
        }), 401

    # --------------------------------------------------------
    # GET REQUEST DATA
    # --------------------------------------------------------

    data = request.get_json(silent=True)

    print("CHAT DATA:", data)

    if not data:

        print("CHAT ERROR: No JSON data received")

        return jsonify({
            "success": False,
            "message": "Invalid request."
        }), 400

    # --------------------------------------------------------
    # GET USER MESSAGE
    # --------------------------------------------------------

    message = str(
        data.get("message", "")
    ).strip()

    print("USER MESSAGE:", message)

    if not message:

        return jsonify({
            "success": False,
            "message": "Please type a question."
        }), 400

    # --------------------------------------------------------
    # GET CURRENT ANALYSIS
    # --------------------------------------------------------

    analysis_result = None

    # First try session
    analysis_result = session.get(
        "analysis_result"
    )

    print(
        "SESSION ANALYSIS FOUND:",
        bool(analysis_result)
    )

    # --------------------------------------------------------
    # IF SESSION DOES NOT HAVE ANALYSIS,
    # GET LATEST ANALYSIS FROM DATABASE
    # --------------------------------------------------------

    if not analysis_result:

        print(
            "No analysis in session. Checking database..."
        )

        current_analysis_id = session.get(
            "analysis_id"
        )

        cursor = mysql.connection.cursor(
            DictCursor
        )

        try:

            # ----------------------------------------------
            # GET CURRENT ANALYSIS
            # ----------------------------------------------

            if current_analysis_id:

                print(
                    "Looking for analysis ID:",
                    current_analysis_id
                )

                cursor.execute(
                    """
                    SELECT *
                    FROM skin_analyses
                    WHERE id = %s
                    AND user_id = %s
                    """,
                    (
                        current_analysis_id,
                        session["user_id"]
                    )
                )

                row = cursor.fetchone()

            # ----------------------------------------------
            # OTHERWISE GET LATEST ANALYSIS
            # ----------------------------------------------

            else:

                print(
                    "No current analysis ID. "
                    "Getting latest analysis..."
                )

                cursor.execute(
                    """
                    SELECT *
                    FROM skin_analyses
                    WHERE user_id = %s
                    ORDER BY created_at DESC
                    LIMIT 1
                    """,
                    (
                        session["user_id"],
                    )
                )

                row = cursor.fetchone()

            # ----------------------------------------------
            # CONVERT DATABASE RESULT
            # ----------------------------------------------

            if row:

                print(
                    "DATABASE ANALYSIS FOUND:",
                    row.get("id")
                )

                analysis_result = (
                    convert_database_analysis(
                        row
                    )
                )

                # Save it into session so future
                # messages don't need another DB query

                session["analysis_result"] = (
                    analysis_result
                )

                session["analysis_id"] = (
                    row.get("id")
                )

                session.modified = True

            else:

                print(
                    "NO SKIN ANALYSIS FOUND IN DATABASE"
                )

        except Exception as error:

            print(
                "CHAT DATABASE ERROR:",
                error
            )

        finally:

            cursor.close()

    # --------------------------------------------------------
    # CHECK WHETHER ANALYSIS EXISTS
    # --------------------------------------------------------

    if not analysis_result:

        print(
            "CHAT ERROR: No skin analysis available"
        )

        return jsonify({

            "success": False,

            "message": (
                "Please complete a skin analysis "
                "before using the SkinAI Assistant."
            )
        }), 400

    # --------------------------------------------------------
    # GENERATE AI RESPONSE
    # --------------------------------------------------------

    try:

        print(
            "Generating SkinAI response..."
        )

        response = generate_chat_response(
            message,
            analysis_result
        )

        print(
            "AI RESPONSE GENERATED:"
        )

        print(
            response
        )

        # ----------------------------------------------------
        # RETURN RESPONSE
        # ----------------------------------------------------

        return jsonify({

            "success": True,

            "response": response

        }), 200

    except Exception as error:

        print(
            "CHAT GENERATION ERROR:",
            error
        )

        return jsonify({

            "success": False,

            "message": (
                "Sorry, I could not process your "
                "question right now."
            )

        }), 500


# ============================================================
# LOGOUT
# ============================================================

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out successfully.",
        "success"
    )

    return redirect(
        url_for("home")
    )


# ============================================================
# 404 ERROR
# ============================================================

@app.errorhandler(404)
def page_not_found(error):

    return render_template(
        "index.html"
    ), 404


# ============================================================
# FILE TOO LARGE
# ============================================================

@app.errorhandler(413)
def file_too_large(error):

    flash(
        "Image is too large. Maximum allowed size is 10 MB.",
        "error"
    )

    return redirect(
        url_for("analysis")
    )


# ============================================================
# START FLASK
# ============================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )