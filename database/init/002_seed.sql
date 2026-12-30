INSERT INTO exercises (slug, title, description, category, difficulty, instructions)
VALUES
    (
        'daily-introduction',
        'Daily Introduction',
        'Practice introducing yourself clearly and confidently.',
        'speaking',
        'beginner',
        'Speak for 60 to 90 seconds about who you are, what you study, and one goal.'
    ),
    (
        'placement-interview-strengths',
        'Interview: Strengths',
        'Practice giving a concise, evidence-based interview answer.',
        'interview',
        'intermediate',
        'Describe one strength, support it with a specific example, and explain its impact.'
    ),
    (
        'structured-opinion',
        'Structured Opinion',
        'Practice expressing an opinion with a clear argument.',
        'fluency',
        'advanced',
        'State your opinion, give two supporting reasons, and finish with a concise conclusion.'
    )
ON CONFLICT (slug) DO NOTHING;
