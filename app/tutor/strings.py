"""Every fixed phrase Samjhao says, in its five languages (HANDOVER.md 6.5).

Each Indian language is written in its own script, with technical and
everyday English words left in Latin letters, the way learners read them in
textbooks. Where a phrase depends on whether Samjhao's voice is male or
female, it is a pair: (male, female).

The Punjabi, Telugu and Kannada phrases still need a check by a native speaker.
"""

LANGUAGES = ("hindi", "english", "punjabi", "telugu", "kannada")

STRINGS = {
    "home_open": {
        "hindi": "कौन सा topic समझाओगे? Mic दबाओ, topic बोलो और समझाना शुरू करो।",
        "english": "Which topic will you explain? Tap the mic, say the topic and start explaining.",
        "punjabi": "ਕਿਹੜਾ topic ਸਮਝਾਓਗੇ? Mic ਦਬਾਓ, topic ਬੋਲੋ ਅਤੇ ਸਮਝਾਉਣਾ ਸ਼ੁਰੂ ਕਰੋ।",
        "telugu": "ఏ topic వివరిస్తావు? Mic నొక్కి, topic చెప్పి వివరించడం మొదలుపెట్టు.",
        "kannada": "ಯಾವ topic ವಿವರಿಸುತ್ತೀಯ? Mic ಒತ್ತಿ, topic ಹೇಳಿ ವಿವರಿಸಲು ಶುರು ಮಾಡು.",
    },
    "ask_level": {
        "hindi": "कौन सी class में हो?",
        "english": "Which class are you in?",
        "punjabi": "ਕਿਹੜੀ class ਵਿੱਚ ਹੋ?",
        "telugu": "నువ్వు ఏ class లో ఉన్నావు?",
        "kannada": "ನೀನು ಯಾವ class ನಲ್ಲಿ ಇದ್ದೀಯ?",
    },
    "narrow_topic": {
        "hindi": "{subject} में कौन सा topic?",
        "english": "Which topic in {subject}?",
        "punjabi": "{subject} ਵਿੱਚ ਕਿਹੜਾ topic?",
        "telugu": "{subject} లో ఏ topic?",
        "kannada": "{subject} ನಲ್ಲಿ ಯಾವ topic?",
    },
    "confirm_topic": {
        "hindi": "तुमने {topic} कहा?",
        "english": "Did you say {topic}?",
        "punjabi": "ਤੁਸੀਂ {topic} ਕਿਹਾ?",
        "telugu": "నువ్వు {topic} అన్నావా?",
        "kannada": "ನೀನು {topic} ಅಂದೆಯಾ?",
    },
    # Said only when the learner named a topic without explaining it yet.
    "start_explain": {
        "hindi": "ठीक है। अब mic दबाओ और इसे अपने शब्दों में समझाओ।",
        "english": "Okay. Now tap the mic and explain it in your own words.",
        "punjabi": "ਠੀਕ ਹੈ। ਹੁਣ mic ਦਬਾਓ ਅਤੇ ਇਸਨੂੰ ਆਪਣੇ ਸ਼ਬਦਾਂ ਵਿੱਚ ਸਮਝਾਓ।",
        "telugu": "సరే. ఇప్పుడు mic నొక్కి, దీన్ని నీ సొంత మాటల్లో వివరించు.",
        "kannada": "ಸರಿ. ಈಗ mic ಒತ್ತಿ, ಇದನ್ನು ನಿನ್ನದೇ ಮಾತುಗಳಲ್ಲಿ ವಿವರಿಸು.",
    },
    "correct": {
        "hindi": "हाँ, बिल्कुल सही।",
        "english": "Yes, exactly right.",
        "punjabi": "ਹਾਂ, ਬਿਲਕੁਲ ਸਹੀ।",
        "telugu": "అవును, సరిగ్గా చెప్పావు.",
        "kannada": "ಹೌದು, ಸರಿಯಾಗಿ ಹೇಳಿದೆ.",
    },
    "say_more": {
        "hindi": "यहाँ थोड़ा और बताओ।",
        "english": "Tell me a little more here.",
        "punjabi": "ਇੱਥੇ ਥੋੜ੍ਹਾ ਹੋਰ ਦੱਸੋ।",
        "telugu": "ఇక్కడ ఇంకొంచెం చెప్పు.",
        "kannada": "ಇಲ್ಲಿ ಸ್ವಲ್ಪ ಇನ್ನೂ ಹೇಳು.",
    },
    "hint_prefix": {
        "hindi": "एक छोटा hint:",
        "english": "A small hint:",
        "punjabi": "ਇੱਕ ਛੋਟਾ hint:",
        "telugu": "ఒక చిన్న hint:",
        "kannada": "ಒಂದು ಚಿಕ್ಕ hint:",
    },
    "done": {
        "hindi": "शाबाश, तुमने पूरा समझा दिया।",
        "english": "Well done, you explained all of it.",
        "punjabi": "ਸ਼ਾਬਾਸ਼, ਤੁਸੀਂ ਪੂਰਾ ਸਮਝਾ ਦਿੱਤਾ।",
        "telugu": "శభాష్, నువ్వు మొత్తం వివరించావు.",
        "kannada": "ಶಭಾಷ್, ನೀನು ಪೂರ್ತಿ ವಿವರಿಸಿದೆ.",
    },
    # Used at the end when a hint or an explanation was needed, so that the
    # app never claims the learner explained everything alone.
    "done_with_help": {
        "hindi": "बढ़िया कोशिश। चलो देखते हैं कौन से points तुमने खुद समझाए।",
        "english": "Good effort. Let us see which points you explained on your own.",
        "punjabi": "ਵਧੀਆ ਕੋਸ਼ਿਸ਼। ਆਓ ਵੇਖੀਏ ਕਿਹੜੇ points ਤੁਸੀਂ ਆਪ ਸਮਝਾਏ।",
        "telugu": "మంచి ప్రయత్నం. నువ్వు సొంతంగా ఏ points వివరించావో చూద్దాం.",
        "kannada": "ಒಳ್ಳೆಯ ಪ್ರಯತ್ನ. ನೀನೇ ಯಾವ points ವಿವರಿಸಿದೆ ಎಂದು ನೋಡೋಣ.",
    },
    # Said before the first hint: it is fine not to know, try once.
    "nudge_first": {
        "hindi": "कोई बात नहीं, यह सोचने वाली बात है। एक बार कोशिश करके देखो।",
        "english": "No problem, this one needs some thought. Give it one try.",
        "punjabi": "ਕੋਈ ਗੱਲ ਨਹੀਂ, ਇਹ ਸੋਚਣ ਵਾਲੀ ਗੱਲ ਹੈ। ਇੱਕ ਵਾਰ ਕੋਸ਼ਿਸ਼ ਕਰਕੇ ਵੇਖੋ।",
        "telugu": "పర్వాలేదు, ఇది ఆలోచించాల్సిన విషయం. ఒకసారి ప్రయత్నించి చూడు.",
        "kannada": "ಪರವಾಗಿಲ್ಲ, ಇದು ಯೋಚಿಸಬೇಕಾದ ವಿಷಯ. ಒಮ್ಮೆ ಪ್ರಯತ್ನಿಸಿ ನೋಡು.",
    },
    # Said before the second hint. Encouraging, never a telling-off, and it
    # makes no claim that the learner is close. Never "don't give up": a
    # learner who wants to stop may simply say so (6 Dec 2026).
    "nudge_again": {
        "hindi": "चलो, इसे और आसान करके देखते हैं।",
        "english": "Let's make this one easier.",
        "punjabi": "ਚਲੋ, ਇਸਨੂੰ ਹੋਰ ਸੌਖਾ ਕਰਕੇ ਵੇਖਦੇ ਹਾਂ।",
        "telugu": "సరే, దీన్ని ఇంకా సులభంగా చూద్దాం.",
        "kannada": "ಸರಿ, ಇದನ್ನು ಇನ್ನೂ ಸುಲಭವಾಗಿ ನೋಡೋಣ.",
    },
    # The learner's own wish (6 Dec 2026). Backups for when the model's own
    # reply cannot be used.
    "stop_ok": {
        "hindi": "ठीक है, यहीं रुकते हैं। जब मन हो, वापस आ जाना।",
        "english": "Sure, we'll stop here. Come back whenever you like.",
        "punjabi": "ਠੀਕ ਹੈ, ਇੱਥੇ ਹੀ ਰੁਕਦੇ ਹਾਂ। ਜਦੋਂ ਮਨ ਕਰੇ, ਵਾਪਸ ਆ ਜਾਣਾ।",
        "telugu": "సరే, ఇక్కడే ఆపేద్దాం. ఎప్పుడు అనిపిస్తే అప్పుడు మళ్ళీ రా.",
        "kannada": "ಸರಿ, ಇಲ್ಲೇ ನಿಲ್ಲಿಸೋಣ. ಯಾವಾಗ ಬೇಕಾದರೂ ಮತ್ತೆ ಬಾ.",
    },
    "tell_all_ok": {
        "hindi": (
            "ठीक है, मैं पूरा explanation दिखा देता हूँ।",
            "ठीक है, मैं पूरा explanation दिखा देती हूँ।",
        ),
        "english": "Sure, here is the whole explanation.",
        "punjabi": (
            "ਠੀਕ ਹੈ, ਮੈਂ ਪੂਰਾ explanation ਦਿਖਾ ਦਿੰਦਾ ਹਾਂ।",
            "ਠੀਕ ਹੈ, ਮੈਂ ਪੂਰਾ explanation ਦਿਖਾ ਦਿੰਦੀ ਹਾਂ।",
        ),
        "telugu": "సరే, పూర్తి explanation చూపిస్తాను.",
        "kannada": "ಸರಿ, ಪೂರ್ತಿ explanation ತೋರಿಸುತ್ತೇನೆ.",
    },
    # Asked once per session at most, after a bare "बस" or "नहीं".
    "stop_or_hint": {
        "hindi": "रोक दूँ, या एक hint दूँ?",
        "english": "Shall I stop here, or give you a hint?",
        "punjabi": "ਰੋਕ ਦਿਆਂ, ਜਾਂ ਇੱਕ hint ਦਿਆਂ?",
        "telugu": "ఇక్కడ ఆపేయనా, లేదా ఒక hint ఇవ్వనా?",
        "kannada": "ಇಲ್ಲೇ ನಿಲ್ಲಿಸಲಾ, ಅಥವಾ ಒಂದು hint ಕೊಡಲಾ?",
    },
    # After explaining the one point the learner asked about.
    "tell_more": {
        "hindi": "एक और सवाल पूछूँ, या पूरा explanation दिखाऊँ?",
        "english": "Shall I ask one more question, or show you the full explanation?",
        "punjabi": "ਇੱਕ ਹੋਰ ਸਵਾਲ ਪੁੱਛਾਂ, ਜਾਂ ਪੂਰਾ explanation ਦਿਖਾਵਾਂ?",
        "telugu": "ఇంకో ప్రశ్న అడగనా, లేదా పూర్తి explanation చూపించనా?",
        "kannada": "ಇನ್ನೊಂದು ಪ್ರಶ್ನೆ ಕೇಳಲಾ, ಅಥವಾ ಪೂರ್ತಿ explanation ತೋರಿಸಲಾ?",
    },
    # Said when both hints are used and the app explains the point itself.
    "explain_lead": {
        "hindi": (
            "तुमने अच्छी कोशिश की। यह वाला मैं समझा देता हूँ।",
            "तुमने अच्छी कोशिश की। यह वाला मैं समझा देती हूँ।",
        ),
        "english": "You tried well. Let me explain this one.",
        "punjabi": (
            "ਤੁਸੀਂ ਚੰਗੀ ਕੋਸ਼ਿਸ਼ ਕੀਤੀ। ਇਹ ਵਾਲਾ ਮੈਂ ਸਮਝਾ ਦਿੰਦਾ ਹਾਂ।",
            "ਤੁਸੀਂ ਚੰਗੀ ਕੋਸ਼ਿਸ਼ ਕੀਤੀ। ਇਹ ਵਾਲਾ ਮੈਂ ਸਮਝਾ ਦਿੰਦੀ ਹਾਂ।",
        ),
        "telugu": "నువ్వు బాగా ప్రయత్నించావు. ఇది నేను వివరిస్తాను.",
        "kannada": "ನೀನು ಚೆನ್ನಾಗಿ ಪ್ರಯತ್ನಿಸಿದೆ. ಇದನ್ನು ನಾನು ವಿವರಿಸುತ್ತೇನೆ.",
    },
    # Asked once the first couple of points are done and more are still open.
    # The learner may say no and go straight to the full explanation.
    "ask_one_more": {
        "hindi": (
            "क्या मैं तुमसे एक और सवाल पूछ सकता हूँ? न चाहो तो 'नहीं' बोल दो, मैं सीधे पूरा explanation दिखा दूँगा।",
            "क्या मैं तुमसे एक और सवाल पूछ सकती हूँ? न चाहो तो 'नहीं' बोल दो, मैं सीधे पूरा explanation दिखा दूँगी।",
        ),
        "english": "May I ask you one more question? If you'd rather not, just say no and I'll show you the full explanation.",
        "punjabi": (
            "ਕੀ ਮੈਂ ਤੁਹਾਨੂੰ ਇੱਕ ਹੋਰ ਸਵਾਲ ਪੁੱਛ ਸਕਦਾ ਹਾਂ? ਨਾ ਚਾਹੋ ਤਾਂ 'ਨਹੀਂ' ਬੋਲ ਦਿਓ, ਮੈਂ ਸਿੱਧਾ ਪੂਰਾ explanation ਦਿਖਾ ਦਿਆਂਗਾ।",
            "ਕੀ ਮੈਂ ਤੁਹਾਨੂੰ ਇੱਕ ਹੋਰ ਸਵਾਲ ਪੁੱਛ ਸਕਦੀ ਹਾਂ? ਨਾ ਚਾਹੋ ਤਾਂ 'ਨਹੀਂ' ਬੋਲ ਦਿਓ, ਮੈਂ ਸਿੱਧਾ ਪੂਰਾ explanation ਦਿਖਾ ਦਿਆਂਗੀ।",
        ),
        "telugu": "నిన్ను ఇంకో ప్రశ్న అడగొచ్చా? వద్దనుకుంటే 'వద్దు' అని చెప్పు, నేరుగా పూర్తి explanation చూపిస్తాను.",
        "kannada": "ನಿನಗೆ ಇನ್ನೊಂದು ಪ್ರಶ್ನೆ ಕೇಳಲಾ? ಬೇಡ ಅಂದರೆ 'ಬೇಡ' ಅನ್ನು, ನೇರವಾಗಿ ಪೂರ್ತಿ explanation ತೋರಿಸುತ್ತೇನೆ.",
    },
    "ask_two_more": {
        "hindi": (
            "क्या मैं तुमसे दो और सवाल पूछ सकता हूँ? न चाहो तो 'नहीं' बोल दो, मैं सीधे पूरा explanation दिखा दूँगा।",
            "क्या मैं तुमसे दो और सवाल पूछ सकती हूँ? न चाहो तो 'नहीं' बोल दो, मैं सीधे पूरा explanation दिखा दूँगी।",
        ),
        "english": "May I ask you two more questions? If you'd rather not, just say no and I'll show you the full explanation.",
        "punjabi": (
            "ਕੀ ਮੈਂ ਤੁਹਾਨੂੰ ਦੋ ਹੋਰ ਸਵਾਲ ਪੁੱਛ ਸਕਦਾ ਹਾਂ? ਨਾ ਚਾਹੋ ਤਾਂ 'ਨਹੀਂ' ਬੋਲ ਦਿਓ, ਮੈਂ ਸਿੱਧਾ ਪੂਰਾ explanation ਦਿਖਾ ਦਿਆਂਗਾ।",
            "ਕੀ ਮੈਂ ਤੁਹਾਨੂੰ ਦੋ ਹੋਰ ਸਵਾਲ ਪੁੱਛ ਸਕਦੀ ਹਾਂ? ਨਾ ਚਾਹੋ ਤਾਂ 'ਨਹੀਂ' ਬੋਲ ਦਿਓ, ਮੈਂ ਸਿੱਧਾ ਪੂਰਾ explanation ਦਿਖਾ ਦਿਆਂਗੀ।",
        ),
        "telugu": "నిన్ను ఇంకో రెండు ప్రశ్నలు అడగొచ్చా? వద్దనుకుంటే 'వద్దు' అని చెప్పు, నేరుగా పూర్తి explanation చూపిస్తాను.",
        "kannada": "ನಿನಗೆ ಇನ್ನೂ ಎರಡು ಪ್ರಶ್ನೆ ಕೇಳಲಾ? ಬೇಡ ಅಂದರೆ 'ಬೇಡ' ಅನ್ನು, ನೇರವಾಗಿ ಪೂರ್ತಿ explanation ತೋರಿಸುತ್ತೇನೆ.",
    },
    # Said when the learner says no to more questions, before the closing line.
    "more_declined": {
        "hindi": "ठीक है।",
        "english": "Sure.",
        "punjabi": "ਠੀਕ ਹੈ।",
        "telugu": "సరే.",
        "kannada": "ಸರಿ.",
    },
    # The recorded line played at the end if the full explanation is still
    # being written. The files are made from these texts by
    # scripts/make_wait_clips.py, into web/clips/.
    "summary_wait": {
        "hindi": (
            "मैं तुम्हारे लिए summary बना रहा हूँ। बस कुछ सेकंड रुको।",
            "मैं तुम्हारे लिए summary बना रही हूँ। बस कुछ सेकंड रुको।",
        ),
        "english": "I'm putting your summary together. Just a few seconds.",
        "punjabi": (
            "ਮੈਂ ਤੁਹਾਡੇ ਲਈ summary ਬਣਾ ਰਿਹਾ ਹਾਂ। ਬੱਸ ਕੁਝ ਸਕਿੰਟ ਰੁਕੋ।",
            "ਮੈਂ ਤੁਹਾਡੇ ਲਈ summary ਬਣਾ ਰਹੀ ਹਾਂ। ਬੱਸ ਕੁਝ ਸਕਿੰਟ ਰੁਕੋ।",
        ),
        "telugu": "నీ కోసం summary తయారు చేస్తున్నాను. కొన్ని సెకన్లు ఆగు.",
        "kannada": "ನಿನಗಾಗಿ summary ತಯಾರಿಸುತ್ತಿದ್ದೇನೆ. ಕೆಲವು ಸೆಕೆಂಡು ತಾಳು.",
    },
    # Read out once the full explanation is ready: what the learner explained
    # on their own, where they needed help, and what was not discussed.
    "summary_green": {
        "hindi": "ये तुमने खुद समझाया: {items}।",
        "english": "You explained these on your own: {items}.",
        "punjabi": "ਇਹ ਤੁਸੀਂ ਆਪ ਸਮਝਾਇਆ: {items}।",
        "telugu": "ఇవి నువ్వు సొంతంగా వివరించావు: {items}.",
        "kannada": "ಇವನ್ನು ನೀನೇ ವಿವರಿಸಿದೆ: {items}.",
    },
    "summary_amber": {
        "hindi": "इनमें थोड़ी मदद लगी: {items}।",
        "english": "You needed a little help with: {items}.",
        "punjabi": "ਇਹਨਾਂ ਵਿੱਚ ਥੋੜ੍ਹੀ ਮਦਦ ਲੱਗੀ: {items}।",
        "telugu": "వీటిలో కొంచెం సహాయం కావాల్సి వచ్చింది: {items}.",
        "kannada": "ಇವುಗಳಲ್ಲಿ ಸ್ವಲ್ಪ ಸಹಾಯ ಬೇಕಾಯಿತು: {items}.",
    },
    "summary_skipped": {
        "hindi": "इन पर आज बात नहीं हुई: {items}।",
        "english": "We didn't get to: {items}.",
        "punjabi": "ਇਹਨਾਂ ਬਾਰੇ ਅੱਜ ਗੱਲ ਨਹੀਂ ਹੋਈ: {items}।",
        "telugu": "వీటి గురించి ఈ రోజు మాట్లాడలేదు: {items}.",
        "kannada": "ಇವುಗಳ ಬಗ್ಗೆ ಇವತ್ತು ಮಾತಾಡಲಿಲ್ಲ: {items}.",
    },
    "summary_end": {
        "hindi": "पूरा explanation और diagram नीचे है।",
        "english": "The full explanation and a diagram are below.",
        "punjabi": "ਪੂਰਾ explanation ਅਤੇ diagram ਹੇਠਾਂ ਹੈ।",
        "telugu": "పూర్తి explanation, diagram కింద ఉన్నాయి.",
        "kannada": "ಪೂರ್ತಿ explanation ಮತ್ತು diagram ಕೆಳಗೆ ಇದೆ.",
    },
    # Joins the last two items of a list: "A, B और C".
    "and_word": {
        "hindi": "और",
        "english": "and",
        "punjabi": "ਅਤੇ",
        "telugu": "మరియు",
        "kannada": "ಮತ್ತು",
    },
    "give_up_button": {
        "hindi": "मुझे नहीं पता",
        "english": "I don't know",
        "punjabi": "ਮੈਨੂੰ ਨਹੀਂ ਪਤਾ",
        "telugu": "నాకు తెలియదు",
        "kannada": "ನನಗೆ ಗೊತ್ತಿಲ್ಲ",
    },
    # Said when the learner taps "show me the full explanation".
    "jump_to_explanation": {
        "hindi": "ठीक है, सीधे पूरे explanation पर चलते हैं।",
        "english": "Sure, let us go straight to the full explanation.",
        "punjabi": "ਠੀਕ ਹੈ, ਸਿੱਧਾ ਪੂਰੇ explanation ਉੱਤੇ ਚਲਦੇ ਹਾਂ।",
        "telugu": "సరే, నేరుగా పూర్తి explanation కి వెళ్దాం.",
        "kannada": "ಸರಿ, ನೇರವಾಗಿ ಪೂರ್ತಿ explanation ಗೆ ಹೋಗೋಣ.",
    },
    "jump_button": {
        "hindi": "सीधे पूरा explanation दिखाओ",
        "english": "Show me the full explanation",
        "punjabi": "ਸਿੱਧਾ ਪੂਰਾ explanation ਦਿਖਾਓ",
        "telugu": "నేరుగా పూర్తి explanation చూపించు",
        "kannada": "ನೇರವಾಗಿ ಪೂರ್ತಿ explanation ತೋರಿಸು",
    },
    # No total: the number of questions is never fixed in advance.
    "question_label": {
        "hindi": "सवाल {n}",
        "english": "Question {n}",
        "punjabi": "ਸਵਾਲ {n}",
        "telugu": "ప్రశ్న {n}",
        "kannada": "ಪ್ರಶ್ನೆ {n}",
    },
    "recap_title": {
        "hindi": "पूरा explanation",
        "english": "The full explanation",
        "punjabi": "ਪੂਰਾ explanation",
        "telugu": "పూర్తి explanation",
        "kannada": "ಪೂರ್ತಿ explanation",
    },
    "recap_loading": {
        "hindi": ("पूरा explanation और diagram बना रहा हूँ। थोड़ा रुको…",
                  "पूरा explanation और diagram बना रही हूँ। थोड़ा रुको…"),
        "english": "Preparing the full explanation and a diagram. One moment…",
        "punjabi": ("ਪੂਰਾ explanation ਅਤੇ diagram ਬਣਾ ਰਿਹਾ ਹਾਂ। ਥੋੜ੍ਹਾ ਰੁਕੋ…",
                    "ਪੂਰਾ explanation ਅਤੇ diagram ਬਣਾ ਰਹੀ ਹਾਂ। ਥੋੜ੍ਹਾ ਰੁਕੋ…"),
        "telugu": "పూర్తి explanation, diagram తయారు చేస్తున్నాను. కొంచెం ఆగు…",
        "kannada": "ಪೂರ್ತಿ explanation ಮತ್ತು diagram ತಯಾರಿಸುತ್ತಿದ್ದೇನೆ. ಸ್ವಲ್ಪ ತಾಳು…",
    },
    "video_soon": {
        "hindi": "Video: तुम्हारी class के लिए इस topic का सबसे अच्छा video जल्द यहाँ जोड़ा जाएगा।",
        "english": "Video: the best video on this topic for your class will be added here soon.",
        "punjabi": "Video: ਤੁਹਾਡੀ class ਲਈ ਇਸ topic ਦਾ ਸਭ ਤੋਂ ਵਧੀਆ video ਛੇਤੀ ਇੱਥੇ ਜੋੜਿਆ ਜਾਵੇਗਾ।",
        "telugu": "Video: నీ class కి ఈ topic పై మంచి video త్వరలో ఇక్కడ చేరుస్తాం.",
        "kannada": "Video: ನಿನ್ನ class ಗೆ ಈ topic ನ ಒಳ್ಳೆಯ video ಬೇಗ ಇಲ್ಲಿ ಸೇರಿಸುತ್ತೇವೆ.",
    },
    "listen_button": {
        "hindi": "सुनो",
        "english": "Listen",
        "punjabi": "ਸੁਣੋ",
        "telugu": "విను",
        "kannada": "ಕೇಳು",
    },
    "not_heard": {
        # Polite, and never blaming the learner (6 Dec 2026: the old line,
        # "bring the phone closer and say it again", sounded rude).
        "hindi": "Sorry, मैं ठीक से सुन नहीं पाया। एक बार फिर बोलोगे?",
        "english": "Sorry, I couldn't quite hear that. Could you say it once more?",
        "punjabi": "Sorry, ਮੈਂ ਠੀਕ ਤਰ੍ਹਾਂ ਸੁਣ ਨਹੀਂ ਸਕਿਆ। ਇੱਕ ਵਾਰ ਫਿਰ ਬੋਲੋਗੇ?",
        "telugu": "Sorry, నాకు సరిగ్గా వినిపించలేదు. ఇంకోసారి చెప్తావా?",
        "kannada": "Sorry, ನನಗೆ ಸರಿಯಾಗಿ ಕೇಳಿಸಲಿಲ್ಲ. ಇನ್ನೊಮ್ಮೆ ಹೇಳ್ತೀಯಾ?",
    },
    "rerecord_button": {
        "hindi": "गलत सुना? फिर से बोलो",
        "english": "Heard it wrong? Say it again",
        "punjabi": "ਗਲਤ ਸੁਣਿਆ? ਫਿਰ ਬੋਲੋ",
        "telugu": "తప్పుగా విన్నానా? మళ్ళీ చెప్పు",
        "kannada": "ತಪ್ಪಾಗಿ ಕೇಳಿಸಿತಾ? ಮತ್ತೆ ಹೇಳು",
    },
    "confirm_word": {
        "hindi": "तुमने {a} कहा या {b}?",
        "english": "Did you say {a} or {b}?",
        "punjabi": "ਤੁਸੀਂ {a} ਕਿਹਾ ਜਾਂ {b}?",
        "telugu": "నువ్వు {a} అన్నావా, {b} అన్నావా?",
        "kannada": "ನೀನು {a} ಅಂದೆಯಾ ಅಥವಾ {b} ಅಂದೆಯಾ?",
    },
    "off_topic": {
        "hindi": "चलो वापस topic पर आते हैं।",
        "english": "Let us come back to the topic.",
        "punjabi": "ਚਲੋ ਵਾਪਸ topic ਉੱਤੇ ਆਉਂਦੇ ਹਾਂ।",
        "telugu": "మళ్ళీ topic కి వద్దాం.",
        "kannada": "ಮತ್ತೆ topic ಗೆ ಬರೋಣ.",
    },
    "unsure_topic": {
        "hindi": "इस topic पर मुझे पूरा भरोसा नहीं है। क्या हम {nearby} पर बात करें?",
        "english": "I am not fully sure about this topic. Shall we talk about {nearby}?",
        "punjabi": "ਇਸ topic ਬਾਰੇ ਮੈਨੂੰ ਪੂਰਾ ਭਰੋਸਾ ਨਹੀਂ ਹੈ। ਕੀ ਅਸੀਂ {nearby} ਬਾਰੇ ਗੱਲ ਕਰੀਏ?",
        "telugu": "ఈ topic మీద నాకు పూర్తి నమ్మకం లేదు. మనం {nearby} గురించి మాట్లాడదామా?",
        "kannada": "ಈ topic ಬಗ್ಗೆ ನನಗೆ ಪೂರ್ತಿ ಖಾತ್ರಿ ಇಲ್ಲ. ನಾವು {nearby} ಬಗ್ಗೆ ಮಾತಾಡೋಣವಾ?",
    },
    "thinking": {
        "hindi": ("सोच रहा हूँ…", "सोच रही हूँ…"),
        "english": "Thinking…",
        "punjabi": ("ਸੋਚ ਰਿਹਾ ਹਾਂ…", "ਸੋਚ ਰਹੀ ਹਾਂ…"),
        "telugu": "ఆలోచిస్తున్నాను…",
        "kannada": "ಯೋಚಿಸುತ್ತಿದ್ದೇನೆ…",
    },
    # Shown while the learner waits, so they know exactly what is happening.
    "thinking_writing": {
        "hindi": ("तुम्हारी बात लिख रहा हूँ…", "तुम्हारी बात लिख रही हूँ…"),
        "english": "Writing down what you said…",
        "punjabi": ("ਤੁਹਾਡੀ ਗੱਲ ਲਿਖ ਰਿਹਾ ਹਾਂ…", "ਤੁਹਾਡੀ ਗੱਲ ਲਿਖ ਰਹੀ ਹਾਂ…"),
        "telugu": "నువ్వు చెప్పింది రాస్తున్నాను…",
        "kannada": "ನೀನು ಹೇಳಿದ್ದನ್ನು ಬರೆಯುತ್ತಿದ್ದೇನೆ…",
    },
    "thinking_topic": {
        "hindi": (
            "तुम्हारा topic समझ रहा हूँ। थोड़ा रुको…",
            "तुम्हारा topic समझ रही हूँ। थोड़ा रुको…",
        ),
        "english": "I am going through your topic. One moment…",
        "punjabi": (
            "ਤੁਹਾਡਾ topic ਸਮਝ ਰਿਹਾ ਹਾਂ। ਥੋੜ੍ਹਾ ਰੁਕੋ…",
            "ਤੁਹਾਡਾ topic ਸਮਝ ਰਹੀ ਹਾਂ। ਥੋੜ੍ਹਾ ਰੁਕੋ…",
        ),
        "telugu": "నీ topic అర్థం చేసుకుంటున్నాను. కొంచెం ఆగు…",
        "kannada": "ನಿನ್ನ topic ಅರ್ಥ ಮಾಡಿಕೊಳ್ಳುತ್ತಿದ್ದೇನೆ. ಸ್ವಲ್ಪ ತಾಳು…",
    },
    # After any answer. It does not promise a question: the next reply may be
    # a hint, an explanation or the end of the session.
    "thinking_question": {
        "hindi": (
            "तुम्हारी बात समझ रहा हूँ। थोड़ा रुको…",
            "तुम्हारी बात समझ रही हूँ। थोड़ा रुको…",
        ),
        "english": "I am going through what you said. One moment…",
        "punjabi": (
            "ਤੁਹਾਡੀ ਗੱਲ ਸਮਝ ਰਿਹਾ ਹਾਂ। ਥੋੜ੍ਹਾ ਰੁਕੋ…",
            "ਤੁਹਾਡੀ ਗੱਲ ਸਮਝ ਰਹੀ ਹਾਂ। ਥੋੜ੍ਹਾ ਰੁਕੋ…",
        ),
        "telugu": "నువ్వు చెప్పింది అర్థం చేసుకుంటున్నాను. కొంచెం ఆగు…",
        "kannada": "ನೀನು ಹೇಳಿದ್ದನ್ನು ಅರ್ಥ ಮಾಡಿಕೊಳ್ಳುತ್ತಿದ್ದೇನೆ. ಸ್ವಲ್ಪ ತಾಳು…",
    },
    "thinking_hint": {
        "hindi": (
            "तुम्हारे लिए एक hint सोच रहा हूँ। थोड़ा रुको…",
            "तुम्हारे लिए एक hint सोच रही हूँ। थोड़ा रुको…",
        ),
        "english": "I am thinking of a hint for you. One moment…",
        "punjabi": (
            "ਤੁਹਾਡੇ ਲਈ ਇੱਕ hint ਸੋਚ ਰਿਹਾ ਹਾਂ। ਥੋੜ੍ਹਾ ਰੁਕੋ…",
            "ਤੁਹਾਡੇ ਲਈ ਇੱਕ hint ਸੋਚ ਰਹੀ ਹਾਂ। ਥੋੜ੍ਹਾ ਰੁਕੋ…",
        ),
        "telugu": "నీ కోసం ఒక hint ఆలోచిస్తున్నాను. కొంచెం ఆగు…",
        "kannada": "ನಿನಗಾಗಿ ಒಂದು hint ಯೋಚಿಸುತ್ತಿದ್ದೇನೆ. ಸ್ವಲ್ಪ ತಾಳು…",
    },
    "new_topic_button": {
        "hindi": "नया topic",
        "english": "New topic",
        "punjabi": "ਨਵਾਂ topic",
        "telugu": "కొత్త topic",
        "kannada": "ಹೊಸ topic",
    },
    "keys_missing": {
        "hindi": "Keys set नहीं हैं, इसलिए Samjhao अभी सुन या जवाब नहीं दे सकता।",
        "english": "Keys are not set, so Samjhao cannot listen or reply yet. "
        "Try the live demo or watch the video.",
    },
    "service_down": {
        "hindi": "अभी थोड़ी दिक्कत आ रही है। थोड़ी देर में फिर से कोशिश करो।",
        "english": "Something is not working right now. Please try again in a little while.",
        "punjabi": "ਹੁਣੇ ਥੋੜ੍ਹੀ ਦਿੱਕਤ ਆ ਰਹੀ ਹੈ। ਥੋੜ੍ਹੀ ਦੇਰ ਬਾਅਦ ਫਿਰ ਕੋਸ਼ਿਸ਼ ਕਰੋ।",
        "telugu": "ఇప్పుడు కొంచెం ఇబ్బంది ఉంది. కాసేపు తర్వాత మళ్ళీ ప్రయత్నించు.",
        "kannada": "ಈಗ ಸ್ವಲ್ಪ ತೊಂದರೆ ಆಗುತ್ತಿದೆ. ಸ್ವಲ್ಪ ಹೊತ್ತಿನ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸು.",
    },
    "daily_cap": {
        "hindi": "आज की demo limit पूरी हो गई है। कल फिर आना, या video देख लो।",
        "english": "Today's demo limit is used up. Please come back tomorrow, or watch the video.",
    },
}


def say(key: str, lang: str = "hindi", voice: str = "male", **values: str) -> str:
    """One fixed phrase in the learner's language and the tutor's voice.

    `lang` is one of LANGUAGES, or "hinglish". Hinglish speakers get the
    Hindi phrase, which already keeps English words in English. A language
    with no phrase falls back to Hindi.
    """
    phrases = STRINGS[key]
    text = phrases.get(lang) or phrases["hindi"]
    if isinstance(text, tuple):
        text = text[1] if voice == "female" else text[0]
    return text.format(**values) if values else text
