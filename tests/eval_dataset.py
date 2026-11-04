EVAL_DATASET = [
    {
        "id": "Q1",
        "question": "Quelles sont les différences entre le NLP et la vision par ordinateur ?",
        "expected_answer_contains": ["NLP", "vision", "texte", "images"],
        "expected_source": {"file": "test_semantic_chunking.pdf", "page": 1},
        "reference_answer": (
            "Le NLP (Natural Language Processing) se concentre sur l'interaction entre les ordinateurs "
            "et le langage humain (texte), tandis que la vision par ordinateur se concentre sur l'analyse "
            "des images et des vidéos. Le NLP traite le langage naturel, la vision traite les images."
        )
    },
    {
        "id": "Q2",
        "question": "Qu'est-ce que le BERT4Rec ?",
        "expected_answer_contains": ["BERT4Rec", "recommandation", "séquentielle"],
        "expected_source": {"file": "test_semantic_chunking.pdf", "page": 1},
        "reference_answer": (
            "Le BERT4Rec est un système de recommandation séquentielle qui prend en compte l'ordre "
            "chronologique des interactions pour faire des prédictions plus précises. Il utilise "
            "un Transformer bidirectionnel."
        )
    },
    {
        "id": "Q3",
        "question": "Qu'est-ce que l'apprentissage fédéré ?",
        "expected_answer_contains": ["fédéré", "confidentialité", "appareils"],
        "expected_source": {"file": "test_semantic_chunking.pdf", "page": 1},
        "reference_answer": (
            "L'apprentissage fédéré est une technique qui permet d'entraîner des modèles sur des "
            "appareils décentralisés, sans partager les données brutes. Chaque appareil entraîne un "
            "modèle localement et envoie uniquement les paramètres au serveur central. Cela garantit "
            "la confidentialité des données."
        )
    },
    {
        "id": "Q4",
        "question": "Quel est le prix d'un iPhone 15 ?",
        "expected_answer_contains": ["pas trouvé", "aucune information", "ne contient pas"],
        "expected_source": None,  # Pas de source attendue (hors sujet)
        "reference_answer": (
            "Je ne trouve pas cette information dans les documents fournis. Le prix d'un iPhone 15 "
            "n'est pas mentionné dans le contexte."
        )
    },
    {
        "id": "Q5",
        "question": "Qu'est-ce que le RAG ?",
        "expected_answer_contains": ["RAG", "Retrieval", "Generation"],
        "expected_source": {"file": "test_semantic_chunking.pdf", "page": 1},
        "reference_answer": (
            "Le RAG (Retrieval-Augmented Generation) est une technique qui combine la recherche "
            "d'informations (Retrieval) et la génération de texte (Generation). Dans un système RAG, "
            "un modèle de langage génère des réponses en se basant sur des documents récupérés."
        )
    }
]