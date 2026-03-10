// SPDX-License-Identifier: GPL-3.0
pragma solidity ^0.8.20;

/*
    ╔═══════════════════════════════════════════════════════════════╗
    ║                    DEVINE NOMBRE - VERSION 4                  ║
    ║               Jeu avec confidentialité du nombre              ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║  Fonctionnalités:                                             ║
    ║  - Multi-parties avec mises ETH                               ║
    ║  - Nombre secret JAMAIS révélé pendant le jeu                 ║
    ║  - A donne un indice (PLUS_GRAND/PLUS_PETIT/CORRECT)          ║
    ║  - En fin de partie, A révèle nombre+sel pour prouver         ║
    ║    son honnêteté → le contrat vérifie tout l'historique       ║
    ║  - Si A a triché (mauvais indice) → B gagne automatiquement  ║
    ╚═══════════════════════════════════════════════════════════════╝
    
    WORKFLOW:
    1. A crée partie avec hash(nombre, sel) — le nombre reste secret
    2. B rejoint (si mise)
    3. B propose un nombre → en attente de réponse de A
    4. A donne un indice (PLUS_GRAND / PLUS_PETIT / CORRECT) SANS
       révéler le nombre → le contrat stocke l'historique
    5. Répéter 3-4 jusqu'à CORRECT ou plus d'essais
    6. A révèle nombre+sel → le contrat vérifie le hash ET
       l'honnêteté de tous les indices donnés
    7. Si A a triché → B gagne le pot. Sinon → résultat normal.
*/

contract DevineNombreV4 {

    // ═══════════════════════════════════════════════════════════════
    // ÉNUMÉRATIONS
    // ═══════════════════════════════════════════════════════════════

    enum Reponse { AUCUNE, PLUS_PETIT, PLUS_GRAND, CORRECT }

    // ═══════════════════════════════════════════════════════════════
    // VARIABLES D'ÉTAT
    // ═══════════════════════════════════════════════════════════════

    uint256 public nombreParties;

    // Infos joueurs par partie
    mapping(uint256 => address payable) public joueurAPartie;
    mapping(uint256 => address payable) public joueurBPartie;
    
    // Infos jeu par partie
    mapping(uint256 => bytes32) public hashSecret;
    mapping(uint256 => uint8) public essaisMaxPartie;
    mapping(uint256 => uint8) public essaisUtilisesPartie;
    mapping(uint256 => Reponse) public derniereReponsePartie;
    
    // Tour par tour
    mapping(uint256 => uint8) public propositionEnAttente;
    mapping(uint256 => bool) public attenteReponse;
    
    // Historique des tours (pour vérification à la révélation)
    mapping(uint256 => uint8[]) internal propositionsHistorique;
    mapping(uint256 => Reponse[]) internal reponsesHistorique;
    
    // État partie
    mapping(uint256 => bool) public terminePartie;
    mapping(uint256 => bool) public joueurBRejoindre;
    mapping(uint256 => address) public gagnantPartie;
    mapping(uint256 => string) public raisonFinPartie;
    mapping(uint256 => bool) public attenteRevele;   // true = jeu fini logiquement, A doit révéler
    mapping(uint256 => bool) public secretRevele;     // true = A a révélé son secret
    
    // Mises par partie
    mapping(uint256 => uint256) public miseAPartie;
    mapping(uint256 => uint256) public miseBPartie;
    mapping(uint256 => uint256) public potPartie;
    
    // Stats globales
    mapping(address => uint256) public victoires;
    mapping(address => uint256) public defaites;

    // ═══════════════════════════════════════════════════════════════
    // ÉVÉNEMENTS
    // ═══════════════════════════════════════════════════════════════

    event PartieCreee(uint256 indexed partieId, address indexed joueurA, address indexed joueurB);
    event JoueurBARejoint(uint256 indexed partieId, address indexed joueurB, uint256 mise);
    event PropositionFaite(uint256 indexed partieId, address indexed joueurB, uint8 nombre);
    event ReponseA(uint256 indexed partieId, uint8 proposition, Reponse reponse);
    event SecretRevele(uint256 indexed partieId, uint8 nombreSecret, bool aTriche);
    event PartieTerminee(uint256 indexed partieId, address indexed gagnant, string raison);

    // ═══════════════════════════════════════════════════════════════
    // MODIFICATEURS
    // ═══════════════════════════════════════════════════════════════

    modifier partieExiste(uint256 _id) {
        require(_id < nombreParties, "Partie inexistante");
        _;
    }

    // ═══════════════════════════════════════════════════════════════
    // FONCTIONS UTILITAIRES
    // ═══════════════════════════════════════════════════════════════

    function calculerHash(uint8 _nombre, bytes32 _sel) public pure returns (bytes32) {
        require(_nombre >= 1 && _nombre <= 100, "Nombre 1-100");
        return keccak256(abi.encodePacked(_nombre, _sel));
    }

    // ═══════════════════════════════════════════════════════════════
    // FONCTIONS PRINCIPALES
    // ═══════════════════════════════════════════════════════════════

    /// @notice Joueur A crée une partie avec un hash du nombre secret
    function creerPartie(bytes32 _hash, address payable _joueurB, uint8 _essaisMax) 
        external payable returns (uint256) 
    {
        require(_hash != bytes32(0), "Hash invalide");
        require(_joueurB != address(0) && _joueurB != msg.sender, "Joueur B invalide");
        require(_essaisMax >= 1 && _essaisMax <= 50, "Essais 1-50");

        uint256 id = nombreParties++;
        
        joueurAPartie[id] = payable(msg.sender);
        joueurBPartie[id] = _joueurB;
        hashSecret[id] = _hash;
        essaisMaxPartie[id] = _essaisMax;
        miseAPartie[id] = msg.value;
        potPartie[id] = msg.value;
        
        if (msg.value == 0) {
            joueurBRejoindre[id] = true;
        }

        emit PartieCreee(id, msg.sender, _joueurB);
        return id;
    }

    /// @notice Joueur B rejoint avec sa mise (si mise requise)
    function rejoindre(uint256 _id) external payable partieExiste(_id) {
        require(msg.sender == joueurBPartie[_id], "Pas joueur B");
        require(!joueurBRejoindre[_id], "Deja rejoint");
        require(!terminePartie[_id], "Partie terminee");
        require(msg.value == miseAPartie[_id], "Mise incorrecte");

        miseBPartie[_id] = msg.value;
        potPartie[_id] += msg.value;
        joueurBRejoindre[_id] = true;

        emit JoueurBARejoint(_id, msg.sender, msg.value);
    }

    /// @notice Joueur B propose un nombre (attend ensuite la réponse de A)
    function proposer(uint256 _id, uint8 _prop) external partieExiste(_id) {
        require(msg.sender == joueurBPartie[_id], "Pas joueur B");
        require(!terminePartie[_id], "Partie terminee");
        require(!attenteRevele[_id], "Attente revelation de A");
        require(joueurBRejoindre[_id], "B doit rejoindre");
        require(!attenteReponse[_id], "Attendre reponse de A");
        require(_prop >= 1 && _prop <= 100, "Proposition 1-100");
        require(essaisUtilisesPartie[_id] < essaisMaxPartie[_id], "Plus d'essais");

        propositionEnAttente[_id] = _prop;
        attenteReponse[_id] = true;
        essaisUtilisesPartie[_id]++;

        emit PropositionFaite(_id, msg.sender, _prop);
    }

    /// @notice Joueur A donne un indice SANS révéler le nombre secret
    function repondre(uint256 _id, Reponse _reponse) external partieExiste(_id) {
        require(msg.sender == joueurAPartie[_id], "Pas joueur A");
        require(!terminePartie[_id], "Partie terminee");
        require(attenteReponse[_id], "Pas de proposition en attente");
        require(
            _reponse == Reponse.PLUS_PETIT || 
            _reponse == Reponse.PLUS_GRAND || 
            _reponse == Reponse.CORRECT, 
            "Reponse invalide"
        );

        uint8 prop = propositionEnAttente[_id];
        
        // Stocker dans l'historique pour vérification ultérieure
        propositionsHistorique[_id].push(prop);
        reponsesHistorique[_id].push(_reponse);
        
        derniereReponsePartie[_id] = _reponse;
        attenteReponse[_id] = false;
        
        emit ReponseA(_id, prop, _reponse);

        // Si CORRECT ou plus d'essais → passer en attente de révélation
        if (_reponse == Reponse.CORRECT || essaisUtilisesPartie[_id] >= essaisMaxPartie[_id]) {
            attenteRevele[_id] = true;
        }
    }

    /// @notice Joueur A révèle le nombre secret en fin de partie
    /// Le contrat vérifie le hash ET l'honnêteté de tous les indices
    function revelerSecret(uint256 _id, uint8 _nombre, bytes32 _sel) external partieExiste(_id) {
        require(msg.sender == joueurAPartie[_id], "Pas joueur A");
        require(attenteRevele[_id], "Pas en attente de revelation");
        require(!secretRevele[_id], "Deja revele");
        require(keccak256(abi.encodePacked(_nombre, _sel)) == hashSecret[_id], "Hash incorrect");
        require(_nombre >= 1 && _nombre <= 100, "Nombre invalide");

        secretRevele[_id] = true;

        // Vérifier l'honnêteté de toutes les réponses de A
        bool aTriche = false;
        for (uint i = 0; i < propositionsHistorique[_id].length; i++) {
            uint8 prop = propositionsHistorique[_id][i];
            Reponse repDonnee = reponsesHistorique[_id][i];
            Reponse repAttendue;
            
            if (prop < _nombre) {
                repAttendue = Reponse.PLUS_GRAND;
            } else if (prop > _nombre) {
                repAttendue = Reponse.PLUS_PETIT;
            } else {
                repAttendue = Reponse.CORRECT;
            }
            
            if (repDonnee != repAttendue) {
                aTriche = true;
                break;
            }
        }

        emit SecretRevele(_id, _nombre, aTriche);

        if (aTriche) {
            // A a triché → B gagne automatiquement
            _terminer(_id, joueurBPartie[_id], "A a triche - B gagne");
        } else {
            // A était honnête → résultat normal
            Reponse derniereRep = reponsesHistorique[_id][reponsesHistorique[_id].length - 1];
            if (derniereRep == Reponse.CORRECT) {
                _terminer(_id, joueurBPartie[_id], "B a trouve!");
            } else {
                _terminer(_id, joueurAPartie[_id], "Plus d'essais - A gagne");
            }
        }
    }

    function _terminer(uint256 _id, address payable _gagnant, string memory _raison) internal {
        terminePartie[_id] = true;
        gagnantPartie[_id] = _gagnant;
        raisonFinPartie[_id] = _raison;

        if (_gagnant == joueurAPartie[_id]) {
            victoires[joueurAPartie[_id]]++;
            defaites[joueurBPartie[_id]]++;
        } else {
            victoires[joueurBPartie[_id]]++;
            defaites[joueurAPartie[_id]]++;
        }

        uint256 gain = potPartie[_id];
        if (gain > 0) {
            potPartie[_id] = 0;
            (bool ok, ) = _gagnant.call{value: gain}("");
            require(ok, "Transfert echoue");
        }

        emit PartieTerminee(_id, _gagnant, _raison);
    }

    // ═══════════════════════════════════════════════════════════════
    // FONCTIONS DE LECTURE - Compatibilité DApp (dernière partie)
    // ═══════════════════════════════════════════════════════════════

    function _lastId() internal view returns (uint256) {
        require(nombreParties > 0, "Aucune partie");
        return nombreParties - 1;
    }

    function joueurA() external view returns (address) { return joueurAPartie[_lastId()]; }
    function joueurB() external view returns (address) { return joueurBPartie[_lastId()]; }
    function essaisMax() external view returns (uint8) { return essaisMaxPartie[_lastId()]; }
    function essaisUtilises() external view returns (uint8) { return essaisUtilisesPartie[_lastId()]; }
    function termine() external view returns (bool) { return terminePartie[_lastId()]; }
    function gagnant() external view returns (address) { return gagnantPartie[_lastId()]; }
    function raisonFin() external view returns (string memory) { return raisonFinPartie[_lastId()]; }
    function miseA() external view returns (uint256) { return miseAPartie[_lastId()]; }
    function miseB() external view returns (uint256) { return miseBPartie[_lastId()]; }
    function pot() external view returns (uint256) { return potPartie[_lastId()]; }
    function joueurBARejoint() external view returns (bool) { return joueurBRejoindre[_lastId()]; }
    function enAttenteReponse() external view returns (bool) { return attenteReponse[_lastId()]; }
    function dernierePropEnAttente() external view returns (uint8) { return propositionEnAttente[_lastId()]; }
    function enAttenteRevele() external view returns (bool) { return attenteRevele[_lastId()]; }

    function derniereReponseTexte() external view returns (string memory) {
        return _repTexte(derniereReponsePartie[_lastId()]);
    }

    function _repTexte(Reponse r) internal pure returns (string memory) {
        if (r == Reponse.AUCUNE) return "AUCUNE";
        if (r == Reponse.PLUS_PETIT) return "PLUS_PETIT";
        if (r == Reponse.PLUS_GRAND) return "PLUS_GRAND";
        return "CORRECT";
    }

    function essaisRestants() external view returns (uint8) {
        uint256 id = _lastId();
        return essaisMaxPartie[id] - essaisUtilisesPartie[id];
    }

    function etat() external view returns (
        bool _termine,
        uint8 _essaisUtilises,
        uint8 _essaisMax,
        string memory _derniereReponse,
        address _gagnant,
        string memory _raison
    ) {
        uint256 id = _lastId();
        return (
            terminePartie[id],
            essaisUtilisesPartie[id],
            essaisMaxPartie[id],
            _repTexte(derniereReponsePartie[id]),
            gagnantPartie[id],
            raisonFinPartie[id]
        );
    }

    function getStats(address _joueur) external view returns (uint256, uint256) {
        return (victoires[_joueur], defaites[_joueur]);
    }

    // Fonctions par ID pour la DApp
    function derniereReponseTextePartie(uint256 _id) external view returns (string memory) {
        return _repTexte(derniereReponsePartie[_id]);
    }

    function getEtatPartie(uint256 _id) external view returns (
        bool _termine,
        bool _attenteReponse,
        uint8 _proposition,
        string memory _derniereReponse,
        bool _attenteRevele
    ) {
        return (
            terminePartie[_id],
            attenteReponse[_id],
            propositionEnAttente[_id],
            _repTexte(derniereReponsePartie[_id]),
            attenteRevele[_id]
        );
    }

    receive() external payable {}
}
