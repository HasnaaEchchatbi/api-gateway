# API Gateway (port 8090) - Lab 5

Lancer : `pip install -r requirements.txt` puis `uvicorn main:app --port 8090`, ensuite `register.ps1`.
Catalogue (auto-enregistrement) : `REGISTRY_URL=http://127.0.0.1:8090/registry`.
Relocalisation : renvoyer `POST /registry/register` avec la nouvelle adresse.

## Analyse
- **Acces direct** : le frontend connait toutes les adresses (couplage fort), chaque service est expose.
- **API Gateway** : point d'entree unique, moins de couplage, CORS centralise. Limite : point de panne unique.
  Elle route seulement, sans logique metier.
- **Liste statique / registre** : la liste est simple mais impose de modifier la Gateway a chaque changement ;
  le registre est flexible mais ajoute de l'infrastructure.
- **Decouverte cote serveur** : la Gateway resout les noms, le frontend ne change pas.
- **Q6** : le patron *Externalized Configuration* (variables d'environnement, fichiers .env) des le debut.

## Limites
Registre en memoire (perdu au redemarrage), sans authentification ni controle de sante : usage local (TP).
La Gateway ne valide pas le JWT : elle transmet `Authorization` au service.
