# ☀️ Morning Boost : ton IA de confiance en soi et d'anglais

Une app sur ton iPhone qui, **chaque matin vers 7h**, t'envoie une notification avec un message généré par l'IA (Google Gemini, ou Groq si tu préfères) :

- 💛 un message d'encouragement personnalisé (avec traduction FR en un clic)
- 🗣️ une affirmation à dire à voix haute (bouton 🔊 pour l'écouter)
- 😂 une blague pour te faire sourire
- 📖 un mot du jour + une expression (définition, traduction, exemple, prononciation audio)
- 🎯 un mini-défi en anglais
- 💬 un **coach IA** avec qui tu discutes en anglais : il te répond, corrige tes fautes gentiment et te booste
- 📚 l'historique de tous tes boosts

Un thème différent chaque jour : lundi motivation, mardi anglais cyber, mercredi humour, jeudi anglais pro, vendredi fierté, samedi slang, dimanche gratitude. L'IA ne répète jamais un mot des 30 derniers jours.

**100 % gratuit** : GitHub héberge l'app (GitHub Pages) et lance l'IA chaque matin (GitHub Actions), la clé Gemini est gratuite.

---

## Comment ça marche

```
6h50 → GitHub Actions lance scripts/daily_boost.py
        ├─ demande à Gemini le boost du jour
        ├─ l'enregistre dans docs/messages/ (l'app l'affiche)
        └─ envoie la notification push à ton iPhone (Web Push / VAPID)
iPhone → notif "Rise and shine, Obine ☀️" → tu touches → l'app s'ouvre
```

---

## Installation (≈ 15 min, une seule fois)

### 1. Clé Gemini (gratuite)
1. Va sur **aistudio.google.com** et connecte-toi avec ton compte Google
2. Clique sur **Get API key** → **Create API key**
3. Garde-la de côté (elle commence par `AIza`)

(Une clé Groq `gsk_...` marche aussi : mets-la dans le secret `GROQ_API_KEY` à la place.)

### 2. Clés de notification (sur ton PC)
```bash
pip install cryptography
python scripts/generate_keys.py
```
→ la clé publique est écrite dans `docs/config.js`
→ la clé **privée** s'affiche : garde-la pour l'étape 4.

### 3. Mets le projet sur GitHub
1. Crée un dépôt **public** (ex : `morning-boost`) sur github.com
2. Envoie-y tous les fichiers de ce dossier (`git push`, ou glisser-déposer dans « Add file → Upload files », en incluant le dossier `.github`)
3. **Settings → Pages** → Source : *Deploy from a branch* → Branch : `main`, dossier `/docs` → Save
4. Après 1-2 min, ton app est en ligne sur `https://TON-PSEUDO.github.io/morning-boost/`

### 4. Les secrets GitHub
**Settings → Secrets and variables → Actions → New repository secret** :

| Nom | Valeur |
|---|---|
| `GEMINI_API_KEY` | ta clé Gemini |
| `VAPID_PRIVATE_KEY` | la clé privée de l'étape 2 |

Optionnel, onglet **Variables** : `ENGLISH_LEVEL` (`A2`, `B1`, `B2`, `C1`, défaut `B1`), `USER_NAME`, `USER_PROFILE` (quelques phrases sur toi en anglais pour personnaliser encore plus).

### 5. Installe l'app sur ton iPhone
1. Ouvre l'adresse GitHub Pages dans **Safari**
2. Bouton **Partager ⬆︎** → **Sur l'écran d'accueil**
3. Ouvre **Boost** depuis l'icône → onglet **🔔 Notifs** → **Activer les notifications** → Autoriser
4. Touche **Copier le code** et colle-le dans un nouveau secret GitHub : `PUSH_SUBSCRIPTIONS`

### 6. Teste tout de suite
GitHub → onglet **Actions** → **Morning Boost** → **Run workflow** → la notif arrive en ~30 s 🎉

Pour le coach 💬 : dans l'app, onglet **Coach**, colle ta clé Gemini une fois (elle reste uniquement sur ton téléphone).

---

## Bon à savoir
- **Heure** : GitHub lance le script à 6h50 ; selon la charge de leurs serveurs, la notif arrive en général entre 6h50 et 7h20. L'heure d'été/hiver est gérée.
- **iOS 16.4 minimum**, et l'app doit être ouverte depuis l'icône de l'écran d'accueil (pas depuis Safari) pour les notifs.
- **Vie privée** : le dépôt est public (obligatoire pour GitHub Pages gratuit), donc les messages du jour sont visibles par qui connaît l'adresse. Les clés restent dans les secrets, jamais dans le code. Si tu préfères, mets `USER_PROFILE` vague.
- **Changer de téléphone / réinstaller** : refais l'étape 5 et remplace le secret `PUSH_SUBSCRIPTIONS`. Pour plusieurs appareils : `[abonnement1, abonnement2]`.
- **Modèle IA** : l'app essaie automatiquement plusieurs modèles Gemini Flash (le plus récent d'abord) et passe au suivant si l'un n'existe plus. Variable `AI_MODEL` pour en forcer un.
- Les commits quotidiens gardent le dépôt actif, donc GitHub ne met pas la tâche en pause.

## Fichiers
```
docs/                  l'app (GitHub Pages)
  index.html           interface : Today, Coach, History, Notifs
  sw.js                service worker : notifications + hors-ligne
  config.js            clé publique VAPID + prénom
  messages/            un fichier JSON par jour
scripts/daily_boost.py génération IA (Gemini/Groq) + envoi de la notif
scripts/generate_keys.py
.github/workflows/daily-boost.yml   planification 7h
```
