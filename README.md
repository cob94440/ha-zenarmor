# Zenarmor (OPNsense) for Home Assistant

Custom Home Assistant integration for **Zenarmor** running on **OPNsense** (via `/api/zenarmor/status`), including an auto-registered Lovelace card (`custom:zenarmor-card`).

## Installation

### Option 1 — Copie directe dans Home Assistant
Copiez le dossier `custom_components/zenarmor` dans `/config/custom_components/zenarmor` sur votre serveur Home Assistant, puis redémarrez Home Assistant.

### Option 2 — Dépôt personnalisé HACS
Publiez ce dossier sur un dépôt GitHub (ou Gitea), puis ajoutez-le en tant que dépôt personnalisé (catégorie **Intégration**) dans HACS.

## Configuration
1. **Paramètres → Appareils et services → + Ajouter une intégration → Zenarmor (OPNsense)**
2. Renseignez :
   - **Hôte** : `192.168.1.1`
   - **Port** : `443`
   - **Clé API** & **Secret API** OPNsense
   - **Vérifier le certificat SSL** : décoché (certificat auto-signé OPNsense)

## Carte Lovelace
La ressource JavaScript est enregistrée automatiquement. Ajoutez simplement :

```yaml
type: custom:zenarmor-card
```
