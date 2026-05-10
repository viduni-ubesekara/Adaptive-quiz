"""Seed MongoDB with the Human Heart lesson and 9 questions (async). Run: python seed_data.py"""

from __future__ import annotations

import asyncio

from app.db import close_db, init_db
from app.documents import Lesson, Question

LESSON_ID = "human-heart-101"

LESSON_DATA = {
    "lessonId": LESSON_ID,
    "title": "The Human Heart",
    "subject": "Biology",
    "gradeLevel": "Year 1",
    "arModuleId": "ar-heart-v1",
    "description": (
        "Explore the structure and function of the human heart through an interactive AR experience. "
        "Learn about the four chambers, blood vessels, valves, and the two circulatory loops."
    ),
    "thumbnailUrl": "",
    "estimatedDuration": 25,
    "isActive": True,
}

QUESTIONS_DATA: list[dict] = [
    {
        "lessonId": LESSON_ID,
        "questionId": "hh-q1",
        "quizLevel": 1,
        "conceptTag": "Heart Function",
        "order": 1,
        "questionText": "What is the primary function of the human heart?",
        "options": [
            "To filter blood and remove waste",
            "To pump blood throughout the body",
            "To produce red blood cells",
            "To store oxygen for muscles",
        ],
        "correctAnswer": "To pump blood throughout the body",
        "shortTheoryExplanation": (
            "The heart is a muscular organ that acts as a pump. It continuously contracts and relaxes to "
            "circulate blood through the pulmonary (lungs) and systemic (body) circuits, delivering oxygen "
            "and nutrients to every cell."
        ),
        "hint": "Think about what the heart does physically — it is a muscle that contracts rhythmically.",
    },
    {
        "lessonId": LESSON_ID,
        "questionId": "hh-q2",
        "quizLevel": 1,
        "conceptTag": "Heart Structure",
        "order": 2,
        "questionText": "How many chambers does the human heart have?",
        "options": ["2", "3", "4", "6"],
        "correctAnswer": "4",
        "shortTheoryExplanation": (
            "The human heart has four chambers: the right atrium, right ventricle, left atrium, and left "
            "ventricle. The atria receive blood, while the ventricles pump blood out. The left and right sides "
            "are separated by the septum."
        ),
        "hint": "Remember: there are two atria (upper) and two ventricles (lower).",
    },
    {
        "lessonId": LESSON_ID,
        "questionId": "hh-q3",
        "quizLevel": 1,
        "conceptTag": "Blood Vessels",
        "order": 3,
        "questionText": "Which blood vessel carries oxygenated blood away from the heart to the body?",
        "options": ["Pulmonary vein", "Vena cava", "Aorta", "Pulmonary artery"],
        "correctAnswer": "Aorta",
        "shortTheoryExplanation": (
            "The aorta is the largest artery in the body. It originates from the left ventricle and carries "
            "oxygen-rich blood to the rest of the body. The pulmonary artery, in contrast, carries "
            "deoxygenated blood from the right ventricle to the lungs."
        ),
        "hint": 'The biggest artery leaving the heart starts with the letter "A".',
    },
    {
        "lessonId": LESSON_ID,
        "questionId": "hh-q4",
        "quizLevel": 2,
        "conceptTag": "Heart Chambers",
        "order": 1,
        "questionText": "What is the specific role of the left ventricle in cardiac function?",
        "options": [
            "Receives deoxygenated blood from the body",
            "Pumps oxygenated blood to the lungs",
            "Pumps oxygenated blood to the entire body via the aorta",
            "Receives oxygenated blood from the lungs",
        ],
        "correctAnswer": "Pumps oxygenated blood to the entire body via the aorta",
        "shortTheoryExplanation": (
            "The left ventricle is the most muscular chamber because it must generate enough force to push "
            "blood through the aorta into the systemic circulation, which covers the entire body. This is "
            "why the left ventricular wall is significantly thicker than the right."
        ),
        "hint": "The left ventricle is the most powerful pump — think about which circuit (systemic vs. pulmonary) needs more pressure.",  # noqa: E501
    },
    {
        "lessonId": LESSON_ID,
        "questionId": "hh-q5",
        "quizLevel": 2,
        "conceptTag": "Circulation",
        "order": 2,
        "questionText": "What is the key difference between pulmonary and systemic circulation?",
        "options": [
            "Pulmonary circulation carries blood to the body; systemic goes to lungs",
            "Pulmonary circulation carries blood to the lungs; systemic carries blood to the body",
            "Both carry oxygenated blood but to different organs",
            "Systemic circulation occurs only in the heart",
        ],
        "correctAnswer": "Pulmonary circulation carries blood to the lungs; systemic carries blood to the body",
        "shortTheoryExplanation": (
            "The heart drives two circulatory loops. Pulmonary circulation (right side of the heart) sends "
            "deoxygenated blood to the lungs to pick up oxygen and release CO₂. Systemic circulation (left "
            "side) delivers oxygenated blood to all body tissues and returns deoxygenated blood to the heart."
        ),
        "hint": '"Pulmonary" comes from the Latin word for lungs. Think about which side of the heart handles lungs.',  # noqa: E501
    },
    {
        "lessonId": LESSON_ID,
        "questionId": "hh-q6",
        "quizLevel": 2,
        "conceptTag": "Heart Sounds",
        "order": 3,
        "questionText": 'What causes the "lub-dub" sound heard when listening to a heartbeat?',
        "options": [
            "Blood rushing through the aorta",
            "The heart muscle contracting",
            "The closing of heart valves during the cardiac cycle",
            "Electrical signals firing in the sinoatrial node",
        ],
        "correctAnswer": "The closing of heart valves during the cardiac cycle",
        "shortTheoryExplanation": (
            '"Lub" (S1) is the sound of the mitral and tricuspid valves closing at the start of ventricular '
            "contraction (systole). \"Dub\" (S2) is the sound of the aortic and pulmonary valves closing at "
            "the end of systole, when the ventricles relax (diastole). Abnormal sounds (murmurs) indicate valve problems."  # noqa: E501
        ),
        "hint": "Heart sounds are caused by something closing, not something opening. Think about the valves.",
    },
    {
        "lessonId": LESSON_ID,
        "questionId": "hh-q7",
        "quizLevel": 3,
        "conceptTag": "Cardiac Pathology",
        "order": 1,
        "questionText": (
            "A patient has a 90% blockage in the left anterior descending (LAD) coronary artery. "
            "Which cardiac process is most critically threatened?"
        ),
        "options": [
            "Electrical conduction through the AV node",
            "Oxygen supply to the left ventricular myocardium",
            "Blood return from systemic veins to the right atrium",
            "Valve movement during diastole",
        ],
        "correctAnswer": "Oxygen supply to the left ventricular myocardium",
        "shortTheoryExplanation": (
            "Coronary arteries supply the heart muscle (myocardium) itself with blood. The LAD artery perfuses "
            "a large portion of the left ventricle and interventricular septum. A 90% blockage severely reduces "
            "oxygen delivery to these tissues, causing ischemia (oxygen deprivation) and potentially "
            "myocardial infarction (heart attack) if untreated."
        ),
        "hint": "Coronary arteries feed the heart muscle itself. Which chamber does the LAD coronary artery serve?",
    },
    {
        "lessonId": LESSON_ID,
        "questionId": "hh-q8",
        "quizLevel": 3,
        "conceptTag": "Cardiac Physiology",
        "order": 2,
        "questionText": (
            "During intense exercise, heart rate increases significantly. At the cellular level, "
            "which mechanism primarily drives this increase?"
        ),
        "options": [
            "Increased parasympathetic (vagal) nerve signals slow the SA node",
            "Sympathetic nervous system releases norepinephrine, accelerating SA node firing rate",
            "The myocardium directly detects low oxygen and self-accelerates",
            "Increased CO₂ in blood activates the AV node directly",
        ],
        "correctAnswer": "Sympathetic nervous system releases norepinephrine, accelerating SA node firing rate",
        "shortTheoryExplanation": (
            "During exercise, the sympathetic nervous system (fight-or-flight) releases norepinephrine (and "
            "the adrenal medulla releases epinephrine). These catecholamines bind to β1-adrenergic receptors "
            "on the sinoatrial (SA) node, increasing its spontaneous depolarization rate — thus increasing "
            "heart rate (chronotropy). Stroke volume also increases (inotropy)."
        ),
        "hint": "Think about the autonomic nervous system. Which branch (sympathetic or parasympathetic) is activated during physical stress?",  # noqa: E501
    },
    {
        "lessonId": LESSON_ID,
        "questionId": "hh-q9",
        "quizLevel": 3,
        "conceptTag": "Heart Structure",
        "order": 3,
        "questionText": (
            "Why does the left ventricle have significantly thicker muscular walls than the right ventricle?"
        ),
        "options": [
            "It holds a larger volume of blood at rest",
            "It must generate higher pressure to pump blood through the systemic circulation",
            "It beats at a faster rate than the right ventricle",
            "It receives blood from both atria simultaneously",
        ],
        "correctAnswer": "It must generate higher pressure to pump blood through the systemic circulation",
        "shortTheoryExplanation": (
            "The systemic circulation spans the entire body and has high vascular resistance (~120 mmHg systolic "
            "pressure needed). The pulmonary circulation is shorter with lower resistance (~25 mmHg). Therefore "
            "the left ventricle must generate ~5× more pressure than the right, requiring far more muscle mass. "
            "This is a classic structure-function relationship in cardiac anatomy."
        ),
        "hint": "Compare the distances each ventricle must push blood — which circuit is longer and needs more pressure?",
    },
]


async def seed() -> None:
    await init_db()

    await Lesson.find(Lesson.lessonId == LESSON_ID).delete()
    await Question.find(Question.lessonId == LESSON_ID).delete()
    print("🗑️  Cleared existing Human Heart lesson data")

    await Lesson(**LESSON_DATA).insert()
    print(f'✅ Lesson created: "{LESSON_DATA["title"]}" ({LESSON_ID})')

    docs = [Question(**q) for q in QUESTIONS_DATA]
    await Question.insert_many(docs)
    print(f"✅ {len(docs)} questions inserted")


async def main_async() -> None:
    try:
        await seed()
        print("\n🎉 Seed complete! Database is ready for testing.")
    finally:
        await close_db()


def main() -> None:
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
