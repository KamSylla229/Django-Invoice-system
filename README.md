# Django Invoice System

Application web de gestion de factures développée avec Django.

## 🚀 Fonctionnalités

- Gestion des clients
- Création de factures
- Ajout d’articles dans une facture
- Calcul automatique des totaux
- Messages Bootstrap dynamiques
- Interface simple et responsive

## 🛠 Technologies utilisées

- Django
- Bootstrap 4
- SQLite
- HTML / CSS / JS

## ⚙️ Installation

```bash
git clone https://github.com/KamSylla229/Django-Invoice-system.git
cd Django-Invoice-system
python -m venv env
source env/bin/activate  # ou env\Scripts\activate sous Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver