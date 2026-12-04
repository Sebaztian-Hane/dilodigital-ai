from services.query_classifier import QueryClassifier

classifier = QueryClassifier()

tests = [
    "Hola",
    "Que es Flask?",
    "Como crear una API REST?",
    "Cuantos proyectos existen?",
    "Cual es el progreso del CRM?",
    "Existe el proyecto PRY-999?",
    "Que proyectos estan completados?",
    "Cuantos proyectos estan en desarrollo?",
    "Que proyectos tiene Carlos Mendoza?",
    "Cual es el avance promedio de los proyectos?",
    "Dame un resumen de proyectos por estado"
]

for message in tests:

    result = classifier.clasificar(message)

    print("\nPregunta:", message)
    print("Clasificacion:", result)

# Prueba de seguimiento
first = classifier.clasificar(
    "Cual es el progreso del CRM?"
)

second = classifier.clasificar(
    "Y quien es su responsable?",
    first
)

print("\nPrueba de seguimiento:")
print(second)
