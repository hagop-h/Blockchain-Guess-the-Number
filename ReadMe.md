# 🎲 Devine Nombre - Projet Blockchain M2 ISD

Projet de développement d'un jeu "Devine le Nombre" sur la blockchain Ethereum avec smart contracts Solidity et une DApp Streamlit.

---

## 📋 Description du Projet

Le jeu **Devine Nombre** est un jeu de devinette où un joueur A choisit un nombre secret entre 1 et 100, et un joueur B doit le deviner en un nombre limité d'essais. Le smart contract donne des indices à chaque proposition : "PLUS GRAND", "PLUS PETIT" ou "CORRECT".

---

## 🎮 Versions du Jeu

### Version 1 - Jeu de Base Simple
📄 **Fichier:** `version1.sol`

**Règles:**
- Joueur A déploie le contrat avec un nombre secret (1-100)
- Joueur A définit l'adresse du joueur B et le nombre max d'essais
- Joueur B propose des nombres
- Le contrat répond: `PLUS_GRAND`, `PLUS_PETIT` ou `CORRECT`
- Si B trouve → B gagne
- Si B épuise ses essais → A gagne

**Déploiement sur Remix:**
```solidity
// Paramètres du constructeur:
_nombreSecret: 42        // Nombre entre 1 et 100
_joueurB: 0x...          // Adresse MetaMask du joueur B
_essaisMax: 10           // Nombre d'essais max (1-50)
```

---

### Version 2 - Avec Récompenses ETH
📄 **Fichier:** `version2.sol`

**Règles:**
- Même principe que V1
- Joueur A déploie avec une **mise en ETH**
- Joueur B doit **rejoindre avec la même mise**
- Le **gagnant remporte tout le pot** (mise A + mise B)

**Déploiement sur Remix:**
```solidity
// Paramètres du constructeur:
_nombreSecret: 42
_joueurB: 0x...
_essaisMax: 10

// IMPORTANT: Ajouter une valeur ETH dans le champ "Value" avant de déployer
// Exemple: 0.1 ETH
```

**Flux de jeu:**
1. A déploie avec mise (ex: 0.1 ETH)
2. B appelle `rejoindre()` avec la même mise (0.1 ETH)
3. B joue avec `proposer(nombre)`
4. Le gagnant reçoit automatiquement le pot (0.2 ETH)

---

### Version 3 - Contrat Générique Multi-Parties
📄 **Fichier:** `version3.sol`

**Règles:**
- **Un seul contrat** pour toutes les parties
- Chaque partie a un **ID unique**
- Supporte les mises ETH (optionnel)
- Plusieurs parties peuvent être jouées **simultanément**

**Fonctions principales:**
```solidity
// Créer une nouvelle partie (retourne l'ID)
creerPartie(nombreSecret, joueurB, essaisMax) → partieId

// Rejoindre une partie avec mise
rejoindre(partieId) payable

// Proposer un nombre
proposer(partieId, nombre) → Reponse

// Consulter une partie
getPartieBase(partieId) → infos principales
getPartieMises(partieId) → infos des mises
```

---

### Version 4 - Confidentialité du Nombre (Commit-Reveal)
📄 **Fichier:** `version4.sol`

**Nouveautés:**
- **Commit par hash**: Le nombre secret est caché via `keccak256(nombre, sel)` — jamais révélé pendant le jeu
- **Tour par tour**: B propose, A donne un **indice** (PLUS_GRAND / PLUS_PETIT / CORRECT) **sans révéler le nombre**
- **Révélation en fin de partie**: A révèle nombre + sel → le contrat vérifie le hash ET l'honnêteté de tous les indices
- **Anti-triche**: Si A a menti sur un indice → B gagne automatiquement le pot
- **Statistiques**: Victoires et défaites par joueur
- **Multi-parties**: Comme V3, un contrat pour plusieurs parties

**Flux de jeu:**
```
1. A génère un sel aléatoire (bytes32) et choisit un nombre (1-100)
2. A calcule le hash : calculerHash(nombre, sel) → hash
3. A crée la partie : creerPartie(hash, joueurB, essaisMax) payable → partieId
4. B rejoint avec sa mise : rejoindre(partieId) payable
5. B propose un nombre : proposer(partieId, nombre)
6. A donne un indice : repondre(partieId, Reponse)
   → Reponse = PLUS_PETIT (1), PLUS_GRAND (2) ou CORRECT (3)
   → Le nombre secret n'est PAS envoyé, seul l'indice est donné
7. Répéter 5-6 jusqu'à CORRECT ou épuisement des essais
8. A révèle son secret : revelerSecret(partieId, nombre, sel)
   → Le contrat vérifie que hash(nombre, sel) == hash initial
   → Le contrat rejoue tous les tours pour vérifier chaque indice
   → Si A a triché → B gagne le pot
```

**Exemple avec Remix:**
```solidity
// Générer un sel (en console Remix ou JS) :
sel = web3.utils.randomHex(32)  // ex: 0x4a8b3f9e...

// Calculer le hash :
calculerHash(42, 0x4a8b3f9e...)  // → 0xabc123...

// Créer la partie :
creerPartie(0xabc123..., 0xAdresseB, 5)  // avec mise ETH optionnelle

// Pendant le jeu, A donne des indices :
repondre(0, 2)  // PLUS_GRAND (la proposition de B était trop petite)
repondre(0, 1)  // PLUS_PETIT (la proposition de B était trop grande)
repondre(0, 3)  // CORRECT (B a trouvé!)

// En fin de partie, A révèle :
revelerSecret(0, 42, 0x4a8b3f9e...)
```

---

## 🖥️ DApp Streamlit

### Installation

```bash
cd dapp
pip install -r requirements.txt
streamlit run app.py
```

### Fonctionnalités

- ✅ Support des 4 versions de contrats
- ✅ Interface responsive et moderne (thème sombre)
- ✅ Connexion via URL RPC (Sepolia, Ganache, etc.)
- ✅ Chargement ABI par fichier JSON ou copier-coller
- ✅ Historique des propositions (session DApp)
- ✅ Affichage des mises et du pot (V2/V3/V4)
- ✅ Fonction "Rejoindre" pour les parties avec mise
- ✅ Gestion multi-parties (V3/V4)
- ✅ Réponse Joueur A par indice (V4)
- ✅ Révélation du secret en fin de partie (V4)
- ✅ Génération de sel et calcul de hash (V4)

### Utilisation

1. **Déployer le contrat** sur Remix avec MetaMask
2. **Copier l'ABI** depuis Remix (Compilation > icône copie ABI)
3. **Lancer la DApp** avec `streamlit run app.py`
4. **Configurer** dans la sidebar:
   - Sélectionner la version
   - Entrer l'URL RPC
   - Charger l'ABI
   - Entrer l'adresse du contrat
   - Entrer la clé privée du joueur B
5. **Cliquer "Connecter"**
6. **Jouer!**

---

## 📁 Structure du Projet

```
Projet/
├── version1.sol              # Smart contract V1 - Base
├── version2.sol              # Smart contract V2 - Récompenses ETH
├── version3.sol              # Smart contract V3 - Multi-parties
├── version4.sol              # Smart contract V4 - Avancée sécurisée
├── README.md                 # Ce fichier
│
└── dapp/
    ├── app.py                # Application Streamlit
    ├── requirements.txt      # Dépendances Python
    ├── README.md             # Documentation DApp
    └── abi/
        ├── DevineNombreV1.json   # ABI Version 1
        ├── DevineNombreV2.json   # ABI Version 2
        ├── DevineNombreV3.json   # ABI Version 3
        └── DevineNombreV4.json   # ABI Version 4
```

---

## 🔧 Configuration Réseau

### Localhost (Ganache)
```
URL RPC: http://127.0.0.1:8545
```

### Sepolia Testnet
```
URL RPC: https://ethereum-sepolia-rpc.publicnode.com
```

### Obtenir des ETH de test
- [Sepolia Faucet](https://sepoliafaucet.com/)
- [Alchemy Faucet](https://www.alchemy.com/faucets/ethereum-sepolia)

---

## 📊 Comparatif des Versions

| Fonctionnalité | V1 | V2 | V3 | V4 |
|----------------|:--:|:--:|:--:|:--:|
| Jeu de base | ✅ | ✅ | ✅ | ✅ |
| Mises ETH | ❌ | ✅ | ✅ (optionnel) | ✅ (optionnel) |
| Multi-parties | ❌ | ❌ | ✅ | ✅ |
| 1 contrat = 1 partie | ✅ | ✅ | ❌ | ❌ |
| Transfert automatique | ❌ | ✅ | ✅ | ✅ |
| Commit-Reveal (hash) | ❌ | ❌ | ❌ | ✅ |
| Historique on-chain | ❌ | ❌ | ❌ | ❌ |
| Statistiques joueurs | ❌ | ❌ | ❌ | ✅ (base) |
| Timeouts | ❌ | ❌ | ❌ | ❌ |
| Annulation partie | ❌ | ❌ | ❌ | ❌ |

---

## ⚠️ Sécurité

> **IMPORTANT:** Ne jamais utiliser une clé privée avec de vrais fonds!

- Utilisez uniquement des réseaux de test (Sepolia, Goerli)
- Ou un réseau local (Ganache, Hardhat)
- La clé privée reste locale dans la DApp

---

## 🛠️ Technologies

- **Solidity** ^0.8.20 - Smart contracts
- **Remix IDE** - Développement et déploiement
- **MetaMask** - Wallet Ethereum
- **Python 3.8+** - Backend DApp
- **Streamlit** - Interface utilisateur
- **Web3.py** - Interaction blockchain

---

## 📝 Licence

Projet académique - M2 ISD Blockchain

---

## 👥 Auteur

Projet réalisé dans le cadre du Master 2 ISD - Module Blockchain
