# 🎲 Devine Nombre - DApp

Application décentralisée (DApp) Streamlit pour interagir avec les smart contracts "Devine Nombre" (V1, V2, V3, V4) déployés sur Ethereum.

## 📋 Prérequis

- Python 3.8+
- MetaMask (extension navigateur)
- Remix IDE (pour déployer le contrat)
- Réseau Ethereum (Sepolia, ou local avec Ganache)

## 🚀 Installation

1. **Créer un environnement virtuel** (recommandé):
```bash
cd dapp
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

2. **Installer les dépendances**:
```bash
pip install -r requirements.txt
```

3. **Lancer l'application**:
```bash
streamlit run app.py
```

## 📖 Guide d'utilisation

### Étape 1: Déployer le contrat sur Remix

1. Ouvrez [Remix IDE](https://remix.ethereum.org/)
2. Créez un nouveau fichier et collez le code du contrat souhaité
3. Compilez le contrat (Solidity 0.8.20)
4. Dans l'onglet "Deploy & Run":
   - Sélectionnez "Injected Provider - MetaMask"
   - Pour V2: ajoutez une valeur ETH dans le champ "Value"
   - Configurez les paramètres du constructeur
   - Cliquez sur "Deploy"
5. Confirmez la transaction dans MetaMask

### Étape 2: Récupérer l'ABI

1. Dans Remix, onglet "Compilation"
2. Cliquez sur l'icône de copie à côté de "ABI"
3. Ou utilisez les fichiers ABI fournis dans le dossier `abi/`

### Étape 3: Configurer la DApp

1. Lancez l'application Streamlit
2. Dans la barre latérale:
   - Choisissez la version du contrat
   - Choisissez le réseau
   - Chargez l'ABI (fichier JSON ou coller)
   - Entrez l'adresse du contrat déployé
   - Entrez la clé privée du Joueur B

### Étape 4: Jouer!

1. Cliquez sur "Connecter"
2. Pour V2/V3 avec mise: cliquez "Rejoindre avec mise"
3. Proposez des nombres entre 1 et 100
4. Suivez les indices et trouvez le nombre mystère!

## 🔧 Configuration réseau

### Localhost (Ganache)
```
URL RPC: http://127.0.0.1:8545
```

### Sepolia Testnet
```
URL RPC: https://ethereum-sepolia-rpc.publicnode.com
```

## 📁 Structure

```
dapp/
├── app.py              # Application Streamlit principale
├── requirements.txt    # Dépendances Python
├── README.md           # Ce fichier
└── abi/
    ├── DevineNombreV1.json   # ABI Version 1
    ├── DevineNombreV2.json   # ABI Version 2
    ├── DevineNombreV3.json   # ABI Version 3
    └── DevineNombreV4.json   # ABI Version 4
```

## 🎮 Versions supportées

| Version | Description | Mise ETH |
|---------|-------------|----------|
| V1 | Jeu de base simple | Non |
| V2 | Avec récompenses | Oui (obligatoire) |
| V3 | Multi-parties | Optionnel |
| V4 | Confidentialité (commit-reveal) | Optionnel |

### Version 4 - Particularités

La V4 utilise un mécanisme **commit-reveal** pour garder le nombre secret confidentiel :

1. **Création** : A génère un sel aléatoire, calcule `hash = keccak256(nombre, sel)`, et crée la partie avec le hash (le nombre n'est jamais envoyé)
2. **Jeu** : B propose des nombres, A répond par un **indice** (PLUS_GRAND / PLUS_PETIT / CORRECT) sans révéler le nombre
3. **Révélation** : En fin de partie, A révèle nombre + sel → le contrat vérifie le hash et l'honnêteté de tous les indices
4. **Anti-triche** : Si A a menti → B gagne automatiquement le pot

## ⚠️ Sécurité

- **NE JAMAIS** utiliser une clé privée avec de vrais fonds
- Utilisez uniquement des réseaux de test
- La clé privée est utilisée localement pour signer les transactions

## 📝 Licence

Projet académique - M2 ISD Blockchain
