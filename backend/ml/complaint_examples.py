"""Training text for the complaint AI: (urgency, sentence) in English, Hindi, Marathi, Hinglish.

Written for this project. It is not the test set: the team writes that by hand in
data/complaints_test.csv, so that the measured accuracy is honest.
"""

EXAMPLES: dict[str, list[tuple[str, str]]] = {
    "crowd": [
        ("high", "too many people, no space to move"), ("high", "people are pushing each other"),
        ("medium", "long queue is not moving"), ("medium", "very crowded here"),
        ("high", "crowd is growing fast at the steps"),
        ("high", "बहुत ज्यादा भीड़ है, चलने की जगह नहीं"), ("high", "लोग एक दूसरे को धक्का दे रहे हैं"),
        ("medium", "लाइन बहुत लंबी है और आगे नहीं बढ़ रही"), ("medium", "यहाँ बहुत भीड़ हो गई है"),
        ("high", "खूप गर्दी झाली आहे, चालायला जागा नाही"), ("high", "लोक एकमेकांना ढकलत आहेत"),
        ("medium", "रांग खूप मोठी आहे आणि पुढे सरकत नाही"), ("medium", "इथे खूप गर्दी आहे"),
        ("high", "bahut zyada bheed hai chalne ki jagah nahi"), ("high", "log dhakka de rahe hain"),
        ("medium", "bhid bahut badh gayi hai"), ("medium", "line aage nahi badh rahi"),
        ("medium", "khup gardi aahe ithe"),
    ],
    "traffic": [
        ("medium", "road is jammed with vehicles"), ("medium", "cars parked in the middle of the road"),
        ("high", "ambulance is stuck in traffic"), ("low", "no place to park the car"),
        ("medium", "buses are blocking the way"),
        ("medium", "सड़क पर गाड़ियों का जाम लगा है"), ("medium", "बीच रास्ते में गाड़ी खड़ी है"),
        ("high", "एम्बुलेंस ट्रैफिक में फंसी है"), ("low", "पार्किंग की जगह नहीं मिल रही"),
        ("medium", "रस्त्यावर वाहनांची कोंडी झाली आहे"), ("medium", "रस्त्याच्या मधोमध गाडी उभी आहे"),
        ("high", "रुग्णवाहिका वाहतुकीत अडकली आहे"), ("low", "पार्किंगला जागा नाही"),
        ("medium", "gadiyon ka jam laga hai road par"), ("medium", "beech raste mein gadi khadi hai"),
        ("high", "ambulance traffic mein fasi hai"), ("low", "parking ki jagah nahi mil rahi"),
        ("medium", "traffic jam zala aahe rastyavar"),
    ],
    "medical": [
        ("high", "old man fell down and is hurt"), ("high", "my mother has chest pain"),
        ("medium", "child has high fever, need a doctor"), ("medium", "someone feels dizzy in the heat"),
        ("high", "a woman broke her leg, need first aid"),
        ("high", "बुजुर्ग गिर गए हैं, चोट लगी है"), ("high", "माँ को सीने में दर्द है"),
        ("medium", "बच्चे को तेज बुखार है, डॉक्टर चाहिए"), ("medium", "गर्मी से चक्कर आ रहे हैं"),
        ("high", "आजोबा पडले, त्यांना लागले आहे"), ("high", "आईच्या छातीत दुखत आहे"),
        ("medium", "मुलाला ताप आहे, डॉक्टर हवा"), ("medium", "उन्हामुळे चक्कर येत आहे"),
        ("high", "ek aadmi gir gaya chot lagi hai"), ("high", "maa ko seene mein dard hai"),
        ("medium", "bacche ko bukhar hai doctor chahiye"), ("medium", "chakkar aa raha hai garmi se"),
        ("high", "khoon nikal raha hai jaldi dawai chahiye"),
    ],
    "security": [
        ("high", "someone stole my bag"), ("high", "men are fighting near the gate"),
        ("medium", "my phone was stolen"), ("high", "a man is troubling women here"),
        ("high", "there is an unattended suspicious bag"),
        ("high", "मेरा बैग चोरी हो गया"), ("high", "गेट के पास लड़ाई हो रही है"),
        ("medium", "मेरा मोबाइल चोरी हो गया"), ("high", "एक आदमी महिलाओं को परेशान कर रहा है"),
        ("high", "माझी बॅग चोरीला गेली"), ("high", "गेटजवळ मारामारी सुरू आहे"),
        ("medium", "माझा मोबाईल चोरीला गेला"), ("high", "एक माणूस महिलांना त्रास देत आहे"),
        ("high", "mera bag chori ho gaya"), ("high", "gate ke paas ladai ho rahi hai"),
        ("medium", "mobile chori ho gaya police chahiye"), ("high", "ek aadmi auraton ko pareshan kar raha hai"),
        ("high", "lawaris bag pada hai shak hai"),
    ],
    "sanitation": [
        ("medium", "toilet is very dirty"), ("low", "garbage is lying everywhere"),
        ("medium", "bad smell from the overflowing drain"), ("low", "dustbin is full"),
        ("medium", "toilets have not been cleaned"),
        ("medium", "शौचालय बहुत गंदा है"), ("low", "हर जगह कचरा पड़ा है"),
        ("medium", "नाली भर गई है और बदबू आ रही है"), ("low", "कूड़ेदान भर गया है"),
        ("medium", "शौचालय खूप घाण आहे"), ("low", "सगळीकडे कचरा पडला आहे"),
        ("medium", "गटार तुंबले आहे, दुर्गंधी येत आहे"), ("low", "कचरापेटी भरली आहे"),
        ("medium", "toilet bahut ganda hai"), ("low", "kachra pada hai har jagah"),
        ("medium", "nali bhar gayi badbu aa rahi hai"), ("low", "dustbin bhar gaya hai safai karo"),
        ("medium", "shauchalay saaf nahi hai"),
    ],
    "water": [
        ("medium", "no drinking water at the tap"), ("medium", "drinking water is dirty"),
        ("low", "water tap is leaking"), ("medium", "water tanker has not come"),
        ("low", "water pressure is low at the drinking point"),
        ("medium", "नल में पीने का पानी नहीं आ रहा"), ("medium", "पीने का पानी गंदा है"),
        ("low", "नल से पानी टपक रहा है"), ("medium", "पानी का टैंकर नहीं आया"),
        ("medium", "नळाला पिण्याचे पाणी येत नाही"), ("medium", "पिण्याचे पाणी घाण आहे"),
        ("low", "नळ गळत आहे"), ("medium", "पाण्याचा टँकर आला नाही"),
        ("medium", "peene ka pani nahi aa raha"), ("medium", "pani ganda aa raha hai nal se"),
        ("low", "nal se pani leak ho raha hai"), ("medium", "pani ka tanker nahi aaya"),
        ("medium", "pinyache pani nahi ithe"),
    ],
    "electricity": [
        ("medium", "street lights are not working, it is dark"), ("medium", "power is gone in this area"),
        ("high", "open electric wire hanging near people"), ("high", "sparks from the electric pole"),
        ("low", "one light is flickering"),
        ("medium", "स्ट्रीट लाइट बंद है, अंधेरा है"), ("medium", "यहाँ बिजली चली गई है"),
        ("high", "बिजली का खुला तार लटक रहा है"), ("high", "बिजली के खंभे से चिंगारी निकल रही है"),
        ("medium", "रस्त्यावरचे दिवे बंद आहेत, अंधार आहे"), ("medium", "इथली वीज गेली आहे"),
        ("high", "विजेची उघडी तार लोंबकळत आहे"), ("high", "विजेच्या खांबातून ठिणग्या येत आहेत"),
        ("medium", "street light band hai andhera hai"), ("medium", "bijli chali gayi hai yahan"),
        ("high", "bijli ka khula taar latak raha hai"), ("high", "khambe se chingari nikal rahi hai"),
        ("medium", "light nahi hai veej geli"),
    ],
    "infrastructure": [
        ("high", "barricade is broken and may fall"), ("medium", "steps are broken and slippery"),
        ("medium", "big hole in the footpath"), ("high", "temporary bridge is shaking"),
        ("low", "direction board is missing"),
        ("high", "बैरिकेड टूट गया है, गिर सकता है"), ("medium", "सीढ़ियाँ टूटी हैं और फिसलन है"),
        ("medium", "फुटपाथ पर बड़ा गड्ढा है"), ("high", "अस्थायी पुल हिल रहा है"),
        ("high", "बॅरिकेड तुटले आहे, पडू शकते"), ("medium", "पायऱ्या तुटल्या आहेत आणि निसरड्या आहेत"),
        ("medium", "फुटपाथवर मोठा खड्डा आहे"), ("high", "तात्पुरता पूल हलत आहे"),
        ("high", "barricade toot gaya hai girne wala hai"), ("medium", "seedhi tooti hui hai fislan hai"),
        ("medium", "raste mein bada gaddha hai"), ("high", "pul hil raha hai"),
        ("low", "rasta batane wala board nahi hai"),
    ],
    "other": [
        ("low", "what time does the aarti start"), ("low", "loudspeaker is too loud"),
        ("low", "shopkeeper is charging too much"), ("low", "need information about buses"),
        ("low", "thank you for the good service"),
        ("low", "आरती कितने बजे शुरू होगी"), ("low", "लाउडस्पीकर की आवाज बहुत तेज है"),
        ("low", "दुकानदार ज्यादा पैसे ले रहा है"), ("low", "बस की जानकारी चाहिए"),
        ("low", "आरती किती वाजता सुरू होईल"), ("low", "लाऊडस्पीकरचा आवाज खूप मोठा आहे"),
        ("low", "दुकानदार जास्त पैसे घेत आहे"), ("low", "बसची माहिती हवी आहे"),
        ("low", "aarti kitne baje hogi"), ("low", "loudspeaker ki awaaz bahut tez hai"),
        ("low", "dukandar zyada paise le raha hai"), ("low", "bus ki jankari chahiye"),
        ("low", "mandir kab khulega batao"),
    ],
}  # fmt: skip

# Words people wrap around the same problem. {} is the problem.
FRAMES = {
    "latin": [
        "{}",
        "{} near the ghat",
        "please help, {}",
        "ramkund pe {}",
        "sir {} jaldi kuch karo",
    ],
    "devanagari": ["{}", "रामकुंड पर {}", "कृपया मदद करें, {}", "घाटाजवळ {}", "{} लवकर मदत करा"],
}


def training_rows() -> list[tuple[str, str, str]]:
    """(text, type, urgency)"""
    rows = []
    for kind, examples in EXAMPLES.items():
        for urgency, text in examples:
            script = (
                "devanagari" if any("\u0900" <= letter <= "\u097f" for letter in text) else "latin"
            )
            rows += [(frame.format(text), kind, urgency) for frame in FRAMES[script]]
    return rows
