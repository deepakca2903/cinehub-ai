"""
Editable curated director collection & filmmaking style metadata.

Contains all 18 requested international directors and 17 requested Indian directors.
IMPORTANT:
- Style profiles are editable recommendation metadata for TF-IDF similarity,
  NOT absolute descriptions of every film directed by these filmmakers.
- No biographies, profile images, TMDB IDs, or fake filmographies are stored here.
  Those fields are fetched strictly from the real TMDB API when configured.
"""

CURATED_DIRECTORS: list[dict] = [
    # ------------------------------------------------------------------ #
    # International Directors (18)                                        #
    # ------------------------------------------------------------------ #
    {
        "name": "Christopher Nolan",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Science Fiction", "Thriller", "Action", "Drama", "Mystery"],
        "style_profile": {
            "traits": ["Nonlinear storytelling", "Time manipulation", "Psychological complexity", "Science fiction", "Mystery"],
            "themes": ["memory", "time", "identity", "reality", "obsession", "sacrifice"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Martin Scorsese",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Crime", "Drama", "Thriller", "Biography"],
        "style_profile": {
            "traits": ["Crime", "Character-driven storytelling", "Morality", "Gangster drama", "Psychological studies"],
            "themes": ["ambition", "guilt", "loyalty", "betrayal", "corruption", "redemption"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "David Fincher",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Thriller", "Crime", "Mystery", "Drama"],
        "style_profile": {
            "traits": ["Psychological thrillers", "Mystery", "Investigation", "Dark narratives", "Suspense"],
            "themes": ["obsession", "identity", "control", "crime", "media", "deception"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Quentin Tarantino",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Crime", "Action", "Drama", "Thriller"],
        "style_profile": {
            "traits": ["Chaptered storytelling", "Sharp dialogue", "Stylized crime", "Genre homage", "Revenge arcs"],
            "themes": ["revenge", "honor", "violence", "pop culture", "justice", "betrayal"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Denis Villeneuve",
        "region": "international",
        "supported_languages": ["English", "French"],
        "known_genres": ["Science Fiction", "Drama", "Thriller", "Mystery"],
        "style_profile": {
            "traits": ["Atmospheric sci-fi", "Visual minimalism", "Philosophical themes", "Slow-burn tension", "Large-scale worldbuilding"],
            "themes": ["communication", "destiny", "humanity", "survival", "identity", "isolation"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Steven Spielberg",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Adventure", "Drama", "Science Fiction", "History", "War"],
        "style_profile": {
            "traits": ["Emotional spectacle", "Humanist storytelling", "Adventure pacing", "Historical drama", "Ensemble warmth"],
            "themes": ["wonder", "family", "courage", "history", "hope", "survival"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Ridley Scott",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Science Fiction", "Action", "Drama", "History", "Thriller"],
        "style_profile": {
            "traits": ["Worldbuilding", "Historical epics", "Atmospheric sci-fi", "Visual texture", "Survival tension"],
            "themes": ["power", "survival", "artificial intelligence", "honor", "empire", "resilience"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "James Cameron",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Science Fiction", "Action", "Adventure", "Romance", "Drama"],
        "style_profile": {
            "traits": ["Epic scale", "Action choreography", "Sci-fi romance", "Technological worldbuilding", "High-stakes survival"],
            "themes": ["nature", "technology", "love", "survival", "resistance", "discovery"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Bong Joon-ho",
        "region": "international",
        "supported_languages": ["Korean", "English"],
        "known_genres": ["Thriller", "Drama", "Comedy", "Crime", "Science Fiction"],
        "style_profile": {
            "traits": ["Genre blending", "Social satire", "Dark humor", "Sharp tonal shifts", "Tension-filled storytelling"],
            "themes": ["class", "family", "inequality", "survival", "systemic tension", "morality"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Alfred Hitchcock",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Thriller", "Mystery", "Crime", "Drama", "Horror"],
        "style_profile": {
            "traits": ["Classic suspense", "Psychological intrigue", "Wrong-man narratives", "Visual clues", "Twist endings"],
            "themes": ["paranoia", "guilt", "obsession", "voyeurism", "deception", "mystery"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Stanley Kubrick",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Drama", "Science Fiction", "Horror", "War", "Thriller"],
        "style_profile": {
            "traits": ["Formal precision", "Philosophical cinema", "Symmetrical framing", "Psychological unease", "Satirical edge"],
            "themes": ["power", "isolation", "human nature", "technology", "war", "madness"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Francis Ford Coppola",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Crime", "Drama", "War", "Thriller"],
        "style_profile": {
            "traits": ["Operatic drama", "Family saga", "Moral decay", "Psychological war portraits", "Lush cinematography"],
            "themes": ["family", "power", "loyalty", "corruption", "ambition", "legacy"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "David Lynch",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Mystery", "Thriller", "Drama", "Horror"],
        "style_profile": {
            "traits": ["Surreal imagery", "Dream logic", "Uncanny mystery", "Suburban noir", "Sound-driven atmosphere"],
            "themes": ["dreams", "identity", "duality", "secrets", "obsession", "memory"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Wes Anderson",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Comedy", "Drama", "Adventure"],
        "style_profile": {
            "traits": ["Symmetrical aesthetics", "Deadpan humor", "Ensemble eccentricity", "Storybook chapters", "Bittersweet nostalgia"],
            "themes": ["family", "friendship", "grief", "belonging", "adventure", "nostalgia"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Guillermo del Toro",
        "region": "international",
        "supported_languages": ["Spanish", "English"],
        "known_genres": ["Fantasy", "Horror", "Drama", "Adventure"],
        "style_profile": {
            "traits": ["Dark fairy tales", "Creature artistry", "Gothic atmosphere", "Empathetic outsiders", "Historical fantasy"],
            "themes": ["monsters", "innocence", "myth", "empathy", "war", "imagination"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Jordan Peele",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Horror", "Thriller", "Mystery", "Science Fiction"],
        "style_profile": {
            "traits": ["Social horror", "Psychological suspense", "Symbolic storytelling", "Dark satire", "Mystery twists"],
            "themes": ["identity", "society", "paranoia", "spectacle", "family", "survival"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Robert Zemeckis",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Drama", "Comedy", "Adventure", "Science Fiction", "Romance"],
        "style_profile": {
            "traits": ["Heartwarming storytelling", "Playful time-spanning arcs", "Visual innovation", "Accessible adventure", "Nostalgic charm"],
            "themes": ["destiny", "friendship", "love", "time", "perseverance", "home"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Peter Jackson",
        "region": "international",
        "supported_languages": ["English"],
        "known_genres": ["Fantasy", "Adventure", "Action", "Drama"],
        "style_profile": {
            "traits": ["Mythic worldbuilding", "Expansive journeys", "Epic battle staging", "Deep camaraderie", "Grand adventure"],
            "themes": ["friendship", "courage", "quest", "temptation", "sacrifice", "hope"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    # ------------------------------------------------------------------ #
    # Indian Directors (17)                                               #
    # ------------------------------------------------------------------ #
    {
        "name": "S. S. Rajamouli",
        "region": "indian",
        "supported_languages": ["Telugu", "Tamil", "Hindi"],
        "known_genres": ["Action", "Drama", "Adventure", "Fantasy"],
        "style_profile": {
            "traits": ["Mythic scale", "High-emotion spectacle", "Heroic confrontation", "Visual grandeur", "Rhythmic action set-pieces"],
            "themes": ["brotherhood", "revolt", "honor", "sacrifice", "destiny", "courage"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Prashanth Neel",
        "region": "indian",
        "supported_languages": ["Kannada", "Telugu", "Hindi"],
        "known_genres": ["Action", "Crime", "Drama", "Thriller"],
        "style_profile": {
            "traits": ["High-contrast noir action", "Elevated mass storytelling", "Intense worldbuilding", "Nonlinear build-up", "Larger-than-life antagonists"],
            "themes": ["power", "ambition", "promise", "empire", "loyalty", "revenge"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Lokesh Kanagaraj",
        "region": "indian",
        "supported_languages": ["Tamil", "Telugu", "Hindi"],
        "known_genres": ["Action", "Crime", "Thriller"],
        "style_profile": {
            "traits": ["Gritty urban thrillers", "Interconnected universe nods", "Night-time action pacing", "Ensemble face-offs", "Propulsive background score"],
            "themes": ["justice", "crime", "syndicate", "redemption", "survival", "duty"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Mani Ratnam",
        "region": "indian",
        "supported_languages": ["Tamil", "Hindi", "Telugu", "Malayalam"],
        "known_genres": ["Drama", "Romance", "Crime", "History", "Thriller"],
        "style_profile": {
            "traits": ["Poetic realism", "Intimate romance against turmoil", "Musical visual storytelling", "Complex human relationships", "Political backdrop"],
            "themes": ["love", "identity", "conflict", "family", "duty", "loyalty"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Lijo Jose Pellissery",
        "region": "indian",
        "supported_languages": ["Malayalam"],
        "known_genres": ["Drama", "Thriller", "Comedy", "Crime", "Mystery"],
        "style_profile": {
            "traits": ["Kinetic long takes", "Experimental narrative rhythm", "Collective chaos", "Dark absurdity", "Immersive soundscape"],
            "themes": ["chaos", "human instinct", "community", "greed", "survival", "faith"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Sandeep Reddy Vanga",
        "region": "indian",
        "supported_languages": ["Telugu", "Hindi"],
        "known_genres": ["Drama", "Crime", "Action", "Romance"],
        "style_profile": {
            "traits": ["Raw emotional intensity", "Flawed obsessive protagonists", "Unfiltered conflict", "Character-first pacing", "Bold musical cues"],
            "themes": ["obsession", "family", "anger", "validation", "love", "consequence"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Rishab Shetty",
        "region": "indian",
        "supported_languages": ["Kannada", "Telugu", "Hindi"],
        "known_genres": ["Drama", "Action", "Thriller", "Comedy", "Adventure"],
        "style_profile": {
            "traits": ["Rooted regional folklore", "Community-driven stories", "Earthy realism", "Mythic climax arcs", "Cultural specificity"],
            "themes": ["folklore", "land", "tradition", "justice", "community", "identity"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Sukumar",
        "region": "indian",
        "supported_languages": ["Telugu", "Hindi"],
        "known_genres": ["Action", "Drama", "Thriller", "Romance"],
        "style_profile": {
            "traits": ["Clever screenplay layering", "Quirky flawed heroes", "Psychological mind-games", "Rustic high-stakes drama", "Sharp twists"],
            "themes": ["ego", "intellect", "love", "ambition", "revenge", "identity"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Vetrimaaran",
        "region": "indian",
        "supported_languages": ["Tamil"],
        "known_genres": ["Drama", "Crime", "Thriller", "Action"],
        "style_profile": {
            "traits": ["Hard-hitting social realism", "Unvarnished character studies", "Systemic critique", "Tense grounded staging", "Emotional urgency"],
            "themes": ["justice", "inequality", "survival", "systemic power", "family", "conscience"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Shankar",
        "region": "indian",
        "supported_languages": ["Tamil", "Telugu", "Hindi"],
        "known_genres": ["Action", "Science Fiction", "Drama", "Thriller"],
        "style_profile": {
            "traits": ["Grand visual spectacle", "Vigilante social themes", "High-concept sci-fi hooks", "Elaborate song visuals", "Dramatic confrontations"],
            "themes": ["corruption", "technology", "justice", "reform", "ambition", "society"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Sanjay Leela Bhansali",
        "region": "indian",
        "supported_languages": ["Hindi"],
        "known_genres": ["Drama", "Romance", "History"],
        "style_profile": {
            "traits": ["Opulent visual framing", "Operatic romance", "Grand musical storytelling", "Color-coded symbolism", "Period grandeur"],
            "themes": ["passion", "devotion", "sacrifice", "honor", "art", "tragedy"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Anurag Kashyap",
        "region": "indian",
        "supported_languages": ["Hindi"],
        "known_genres": ["Crime", "Drama", "Thriller", "Action"],
        "style_profile": {
            "traits": ["Raw independent energy", "Multi-generational crime sagas", "Gritty realism", "Dark humor", "Nonlinear tension"],
            "themes": ["revenge", "politics", "crime", "alienation", "ambition", "morality"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Rajkumar Hirani",
        "region": "indian",
        "supported_languages": ["Hindi"],
        "known_genres": ["Comedy", "Drama"],
        "style_profile": {
            "traits": ["Heartwarming social comedy", "Emotional payoff", "Satirical clarity", "Memorable friendship arcs", "Accessible storytelling"],
            "themes": ["friendship", "education", "empathy", "passion", "hope", "honesty"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Gautham Vasudev Menon",
        "region": "indian",
        "supported_languages": ["Tamil", "Telugu", "Hindi"],
        "known_genres": ["Romance", "Action", "Thriller", "Crime", "Drama"],
        "style_profile": {
            "traits": ["Stylish urban romance", "Voiceover introspection", "Sleek police thrillers", "Melodic atmosphere", "Modern relationships"],
            "themes": ["love", "duty", "memory", "loss", "identity", "justice"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Adoor Gopalakrishnan",
        "region": "indian",
        "supported_languages": ["Malayalam"],
        "known_genres": ["Drama"],
        "style_profile": {
            "traits": ["Contemplative art cinema", "Subtle psychological realism", "Measured pacing", "Historical transition studies", "Minimalist sound"],
            "themes": ["alienation", "change", "memory", "society", "solitude", "morality"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Ram",
        "region": "indian",
        "supported_languages": ["Tamil", "Malayalam"],
        "known_genres": ["Drama"],
        "style_profile": {
            "traits": ["Deeply empathetic drama", "Intimate family portraits", "Poetic social commentary", "Unflinching emotional honesty", "Humanist focus"],
            "themes": ["fatherhood", "society", "compassion", "loneliness", "dignity", "love"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
    {
        "name": "Jeethu Joseph",
        "region": "indian",
        "supported_languages": ["Malayalam", "Tamil", "Hindi"],
        "known_genres": ["Thriller", "Mystery", "Crime", "Drama"],
        "style_profile": {
            "traits": ["Ingenious plot architecture", "Family-centered suspense", "Methodical investigation", "Twist-driven endings", "Grounded tension"],
            "themes": ["family", "investigation", "deception", "alibi", "secrets", "survival"],
            "note": "Editable recommendation metadata reflecting recurring motifs in several films.",
        },
    },
]

# Factual credits ONLY for movies already stored in cinehub_ai_db (titles matched case-insensitively)
KNOWN_LOCAL_MOVIE_CREDITS: dict[str, str] = {
    "inception": "Christopher Nolan",
    "interstellar": "Christopher Nolan",
    "the dark knight": "Christopher Nolan",
    "fight club": "David Fincher",
    "forrest gump": "Robert Zemeckis",
    "terminator 2": "James Cameron",
    "the godfather": "Francis Ford Coppola",
    "rrr": "S. S. Rajamouli",
    "kgf chapter 2": "Prashanth Neel",
    "saving private ryan": "Steven Spielberg",
    "3 idiots": "Rajkumar Hirani",
    "titanic": "James Cameron",
}
