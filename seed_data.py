#!/usr/bin/env python3
"""
Script de peuplement de la base de données avec des données factices
Usage: python seed_data.py
"""

import sys
import random
from pathlib import Path
from datetime import datetime, timedelta
from decimal import Decimal

# Ajouter le répertoire racine au path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from faker import Faker
    from sqlalchemy.orm import Session
    from app.core.database import SessionLocal, engine
    from app.core.security import get_password_hash
    from app.models import (
        User, Device, RefreshToken, Family, FamilyMember, FamilyRole,
        Envelope, Account, AccountType, AccountStatus, Transaction,
        TransactionType, TransactionStatus, Investment, InvestmentType,
        InvestmentStatus, RiskTolerance, Portfolio, Holding,
        Notification, NotificationType, NotificationChannel, NotificationStatus,
        AuditLog, ActionType
    )
except ImportError as e:
    print(f"❌ Erreur d'import: {e}")
    print("💡 Assurez-vous que toutes les dépendances sont installées")
    sys.exit(1)

# Initialiser Faker en français
fake = Faker('fr_FR')
Faker.seed(42)  # Pour reproductibilité


def create_users(db: Session, count: int = 10):
    """Créer des utilisateurs"""
    print(f"👤 Création de {count} utilisateurs...")
    users = []
    
    for i in range(count):
        user = User(
            email=fake.unique.email(),
            hashed_password=get_password_hash("Password123!"),
            first_name=fake.first_name(),
            last_name=fake.last_name(),
            phone=fake.phone_number(),
            is_active=True,
            is_verified=random.choice([True, True, True, False]),  # 75% vérifiés
            currency="XOF",
            language="fr",
            timezone="Africa/Libreville",
            consent_marketing=random.choice([True, False]),
            consent_data_processing=True,
            consent_location=random.choice([True, False]),
            created_at=fake.date_time_between(start_date='-1y', end_date='now'),
            last_login_at=fake.date_time_between(start_date='-30d', end_date='now')
        )
        users.append(user)
        db.add(user)
    
    db.commit()
    print(f"   ✅ {len(users)} utilisateurs créés")
    return users


def create_devices(db: Session, users: list):
    """Créer des devices pour les utilisateurs"""
    print(f"📱 Création de devices...")
    devices = []
    device_types = ['ios', 'android', 'web']
    
    for user in users:
        # Chaque utilisateur a 1-3 devices
        for _ in range(random.randint(1, 3)):
            device_type = random.choice(device_types)
            device = Device(
                user_id=user.id,
                device_id=fake.uuid4(),
                device_type=device_type,
                device_name=f"{device_type.capitalize()} {fake.random_element(['Phone', 'Tablet', 'Desktop'])}",
                push_token=fake.sha256() if random.random() > 0.3 else None,
                os_version=fake.random_element(['15.0', '14.0', '16.0']) if device_type != 'web' else None,
                app_version=f"1.{random.randint(0, 5)}.{random.randint(0, 10)}",
                is_active=random.choice([True, True, True, False]),
                last_seen_at=fake.date_time_between(start_date='-7d', end_date='now')
            )
            devices.append(device)
            db.add(device)
    
    db.commit()
    print(f"   ✅ {len(devices)} devices créés")
    return devices


def create_families(db: Session, users: list, count: int = 5):
    """Créer des familles"""
    print(f"👨‍👩‍👧‍👦 Création de {count} familles...")
    families = []
    
    for i in range(count):
        owner = random.choice(users)
        family = Family(
            name=f"Famille {fake.last_name()}",
            description=fake.sentence(),
            owner_id=owner.id,
            currency="XOF",
            timezone="Africa/Libreville",
            is_active=True,
            created_at=fake.date_time_between(start_date='-1y', end_date='now')
        )
        families.append(family)
        db.add(family)
    
    db.commit()
    print(f"   ✅ {len(families)} familles créées")
    return families


def create_family_members(db: Session, families: list, users: list):
    """Créer des membres de famille"""
    print(f"👥 Ajout de membres aux familles...")
    members = []
    
    for family in families:
        # Ajouter le propriétaire
        owner_member = FamilyMember(
            family_id=family.id,
            user_id=family.owner_id,
            role=FamilyRole.OWNER,
            can_manage_envelopes=True,
            can_manage_transactions=True,
            can_manage_investments=True,
            can_invite_members=True,
            can_approve_transactions=True,
            can_view_reports=True,
            can_export_data=True,
            can_manage_family_settings=True,
            can_delete_transactions=True,
            can_modify_budgets=True,
            is_active=True
        )
        members.append(owner_member)
        db.add(owner_member)
        
        # Ajouter 1-4 autres membres
        available_users = [u for u in users if u.id != family.owner_id]
        for _ in range(random.randint(1, 4)):
            if not available_users:
                break
            member_user = random.choice(available_users)
            available_users.remove(member_user)
            
            role = random.choice([FamilyRole.ADMIN, FamilyRole.MEMBER, FamilyRole.VIEWER])
            member = FamilyMember(
                family_id=family.id,
                user_id=member_user.id,
                role=role,
                can_manage_envelopes=role in [FamilyRole.ADMIN, FamilyRole.MEMBER],
                can_manage_transactions=role in [FamilyRole.ADMIN, FamilyRole.MEMBER],
                can_manage_investments=role == FamilyRole.ADMIN,
                can_invite_members=role == FamilyRole.ADMIN,
                can_approve_transactions=role == FamilyRole.ADMIN,
                can_view_reports=True,
                can_export_data=role == FamilyRole.ADMIN,
                can_manage_family_settings=role == FamilyRole.ADMIN,
                can_delete_transactions=role == FamilyRole.ADMIN,
                can_modify_budgets=role in [FamilyRole.ADMIN, FamilyRole.MEMBER],
                invited_by=family.owner_id,
                is_active=True
            )
            members.append(member)
            db.add(member)
    
    db.commit()
    print(f"   ✅ {len(members)} membres ajoutés")
    return members


def create_envelopes(db: Session, users: list, families: list):
    """Créer des enveloppes budgétaires"""
    print(f"💰 Création d'enveloppes...")
    envelopes = []
    envelope_types = ['epargne', 'factures', 'reves', 'depenses_perso', 'loisirs', 'alimentation']
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F']
    
    # Enveloppes personnelles
    for user in users[:5]:  # Pour les 5 premiers utilisateurs
        for _ in range(random.randint(2, 5)):
            envelope = Envelope(
                user_id=user.id,
                name=fake.catch_phrase()[:50],
                description=fake.sentence(),
                type=random.choice(envelope_types),
                balance=Decimal(random.randint(0, 5000000)) / 100,
                goal_amount=Decimal(random.randint(100000, 10000000)) / 100 if random.random() > 0.3 else None,
                color=random.choice(colors),
                icon=random.choice(['wallet', 'piggy-bank', 'chart-line', 'home', 'car', 'gift']),
                is_hidden=random.random() < 0.1,
                created_at=fake.date_time_between(start_date='-6m', end_date='now')
            )
            envelopes.append(envelope)
            db.add(envelope)
    
    # Enveloppes familiales
    for family in families:
        for _ in range(random.randint(3, 7)):
            envelope = Envelope(
                family_id=family.id,
                name=fake.catch_phrase()[:50],
                description=fake.sentence(),
                type=random.choice(envelope_types),
                balance=Decimal(random.randint(0, 10000000)) / 100,
                goal_amount=Decimal(random.randint(500000, 20000000)) / 100 if random.random() > 0.2 else None,
                color=random.choice(colors),
                icon=random.choice(['wallet', 'piggy-bank', 'chart-line', 'home', 'car', 'gift']),
                is_hidden=False,
                created_at=fake.date_time_between(start_date='-6m', end_date='now')
            )
            envelopes.append(envelope)
            db.add(envelope)
    
    db.commit()
    print(f"   ✅ {len(envelopes)} enveloppes créées")
    return envelopes


def create_accounts(db: Session, users: list, families: list):
    """Créer des comptes bancaires"""
    print(f"🏦 Création de comptes bancaires...")
    accounts = []
    
    for user in users[:7]:
        for _ in range(random.randint(1, 3)):
            account = Account(
                user_id=user.id,
                name=f"Compte {fake.random_element(['Courant', 'Épargne', 'Joint'])}",
                type=random.choice(list(AccountType)),
                status=random.choice([AccountStatus.ACTIVE, AccountStatus.ACTIVE, AccountStatus.ACTIVE, AccountStatus.INACTIVE]),
                balance=Decimal(random.randint(0, 50000000)) / 100,
                currency="XOF",
                provider=random.choice(['manual', 'plaid', 'saltedge']),
                created_at=fake.date_time_between(start_date='-2y', end_date='now')
            )
            accounts.append(account)
            db.add(account)
    
    db.commit()
    print(f"   ✅ {len(accounts)} comptes créés")
    return accounts


def create_transactions(db: Session, users: list, envelopes: list, accounts: list):
    """Créer des transactions"""
    print(f"💸 Création de transactions...")
    transactions = []
    categories = [
        'alimentation', 'transport', 'logement', 'santé', 'loisirs',
        'éducation', 'vêtements', 'restaurant', 'courses', 'essence',
        'factures', 'abonnements', 'cadeaux', 'voyage', 'sport'
    ]
    merchants = [
        'Carrefour', 'Casino', 'Station Total', 'Orange Money',
        'MTN Mobile', 'Restaurant Le Bistro', 'Pharmacie Plus',
        'Boutique Mode', 'Librairie Scolaire', 'Gym Center'
    ]
    
    for user in users[:7]:
        user_envelopes = [e for e in envelopes if e.user_id == user.id]
        user_accounts = [a for a in accounts if a.user_id == user.id]
        
        if not user_envelopes and not user_accounts:
            continue
        
        # Créer 10-50 transactions par utilisateur
        for _ in range(random.randint(10, 50)):
            tx_type = random.choice([TransactionType.EXPENSE, TransactionType.EXPENSE, TransactionType.EXPENSE, TransactionType.INCOME])
            
            transaction = Transaction(
                user_id=user.id,
                envelope_id=random.choice(user_envelopes).id if user_envelopes and random.random() > 0.3 else None,
                account_id=random.choice(user_accounts).id if user_accounts and random.random() > 0.5 else None,
                amount=Decimal(random.randint(500, 500000)) / 100,
                currency="XOF",
                type=tx_type,
                status=random.choice([TransactionStatus.COMPLETED, TransactionStatus.COMPLETED, TransactionStatus.COMPLETED, TransactionStatus.PENDING]),
                description=fake.sentence()[:100],
                merchant=random.choice(merchants) if tx_type == TransactionType.EXPENSE else None,
                category=random.choice(categories),
                transaction_date=fake.date_between(start_date='-6m', end_date='today'),
                is_ml_categorized=random.choice([True, False]),
                ml_category_confidence=Decimal(random.randint(70, 99)) / 100 if random.random() > 0.5 else None,
                created_at=fake.date_time_between(start_date='-6m', end_date='now'),
                created_by=user.id
            )
            transactions.append(transaction)
            db.add(transaction)
    
    db.commit()
    print(f"   ✅ {len(transactions)} transactions créées")
    return transactions


def create_investments(db: Session, users: list, families: list):
    """Créer des investissements"""
    print(f"📈 Création d'investissements...")
    investments = []
    
    for user in users[:5]:
        for _ in range(random.randint(0, 3)):
            start_date = fake.date_between(start_date='-2y', end_date='today')
            investment = Investment(
                owner_user_id=user.id,
                name=f"Investissement {fake.company()}",
                description=fake.sentence(),
                type=random.choice(list(InvestmentType)),
                status=random.choice([InvestmentStatus.ACTIVE, InvestmentStatus.ACTIVE, InvestmentStatus.DRAFT]),
                amount_principal=Decimal(random.randint(1000000, 50000000)) / 100,
                currency="XOF",
                current_value=Decimal(random.randint(1000000, 60000000)) / 100,
                start_date=start_date,
                expected_horizon_months=random.randint(12, 120),
                risk_tolerance=random.choice(list(RiskTolerance)),
                created_at=fake.date_time_this_year(),
                created_by=user.id
            )
            investments.append(investment)
            db.add(investment)
    
    db.commit()
    print(f"   ✅ {len(investments)} investissements créés")
    return investments


def create_portfolios(db: Session, users: list):
    """Créer des portefeuilles"""
    print(f"📊 Création de portefeuilles...")
    portfolios = []
    
    for user in users[:4]:
        portfolio = Portfolio(
            user_id=user.id,
            name=f"Portefeuille {fake.random_element(['Principal', 'Retraite', 'Épargne'])}",
            description=fake.sentence(),
            total_value=Decimal(random.randint(5000000, 100000000)) / 100,
            total_cost=Decimal(random.randint(4000000, 90000000)) / 100,
            currency="XOF",
            benchmark=random.choice(['CAC 40', 'S&P 500', 'BRVM Composite']),
            rebalancing_frequency=random.choice(['monthly', 'quarterly', 'annually']),
            created_at=fake.date_time_this_year()
        )
        portfolios.append(portfolio)
        db.add(portfolio)
    
    db.commit()
    print(f"   ✅ {len(portfolios)} portefeuilles créés")
    
    # Créer des holdings
    print(f"📌 Création de holdings...")
    holdings = []
    symbols = ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA', 'SGBC', 'ONTBF', 'BICC', 'ETIT']
    
    for portfolio in portfolios:
        for _ in range(random.randint(3, 8)):
            symbol = random.choice(symbols)
            quantity = Decimal(random.randint(1, 100))
            avg_cost = Decimal(random.randint(1000, 50000)) / 100
            current_price = avg_cost * Decimal(random.uniform(0.8, 1.3))
            
            holding = Holding(
                portfolio_id=portfolio.id,
                symbol=symbol,
                name=f"{symbol} Stock",
                asset_type=random.choice(['stock', 'etf', 'bond', 'crypto']),
                quantity=quantity,
                average_cost=avg_cost,
                current_price=current_price,
                current_value=quantity * current_price,
                created_at=fake.date_time_this_year()
            )
            holdings.append(holding)
            db.add(holding)
    
    db.commit()
    print(f"   ✅ {len(holdings)} holdings créés")
    return portfolios, holdings


def create_notifications(db: Session, users: list, families: list):
    """Créer des notifications"""
    print(f"🔔 Création de notifications...")
    notifications = []
    
    for user in users[:6]:
        for _ in range(random.randint(5, 15)):
            notification = Notification(
                user_id=user.id,
                title=fake.sentence()[:50],
                message=fake.sentence(),
                type=random.choice(list(NotificationType)),
                channel=random.choice(list(NotificationChannel)),
                status=random.choice([NotificationStatus.READ, NotificationStatus.READ, NotificationStatus.SENT, NotificationStatus.DELIVERED]),
                created_at=fake.date_time_between(start_date='-30d', end_date='now'),
                sent_at=fake.date_time_between(start_date='-30d', end_date='now') if random.random() > 0.2 else None,
                read_at=fake.date_time_between(start_date='-25d', end_date='now') if random.random() > 0.5 else None
            )
            notifications.append(notification)
            db.add(notification)
    
    db.commit()
    print(f"   ✅ {len(notifications)} notifications créées")
    return notifications


def create_audit_logs(db: Session, users: list, families: list):
    """Créer des logs d'audit"""
    print(f"📝 Création de logs d'audit...")
    audit_logs = []
    
    target_types = ['envelope', 'transaction', 'investment', 'user', 'family', 'account']
    
    for user in users[:6]:
        for _ in range(random.randint(10, 30)):
            audit_log = AuditLog(
                user_id=user.id,
                family_id=random.choice(families).id if families and random.random() > 0.5 else None,
                target_type=random.choice(target_types),
                target_id=fake.uuid4(),
                action_type=random.choice(list(ActionType)),
                description=fake.sentence(),
                ip_address=fake.ipv4(),
                user_agent=fake.user_agent(),
                created_at=fake.date_time_between(start_date='-3m', end_date='now')
            )
            audit_logs.append(audit_log)
            db.add(audit_log)
    
    db.commit()
    print(f"   ✅ {len(audit_logs)} logs d'audit créés")
    return audit_logs


def main():
    """Fonction principale"""
    print("=" * 70)
    print("🌱 Peuplement de la Base de Données avec Faker")
    print("=" * 70)
    print()
    
    db = SessionLocal()
    
    try:
        # Créer les données dans l'ordre des dépendances
        users = create_users(db, count=10)
        devices = create_devices(db, users)
        families = create_families(db, users, count=5)
        family_members = create_family_members(db, families, users)
        envelopes = create_envelopes(db, users, families)
        accounts = create_accounts(db, users, families)
        transactions = create_transactions(db, users, envelopes, accounts)
        investments = create_investments(db, users, families)
        portfolios, holdings = create_portfolios(db, users)
        notifications = create_notifications(db, users, families)
        audit_logs = create_audit_logs(db, users, families)
        
        print()
        print("=" * 70)
        print("🎉 Peuplement terminé avec succès!")
        print("=" * 70)
        print()
        print("📊 Résumé:")
        print(f"   👤 Utilisateurs: {len(users)}")
        print(f"   📱 Devices: {len(devices)}")
        print(f"   👨‍👩‍👧‍👦 Familles: {len(families)}")
        print(f"   👥 Membres de famille: {len(family_members)}")
        print(f"   💰 Enveloppes: {len(envelopes)}")
        print(f"   🏦 Comptes: {len(accounts)}")
        print(f"   💸 Transactions: {len(transactions)}")
        print(f"   📈 Investissements: {len(investments)}")
        print(f"   📊 Portefeuilles: {len(portfolios)}")
        print(f"   📌 Holdings: {len(holdings)}")
        print(f"   🔔 Notifications: {len(notifications)}")
        print(f"   📝 Logs d'audit: {len(audit_logs)}")
        print()
        print("💡 Identifiants de test:")
        print(f"   Email: {users[0].email}")
        print(f"   Mot de passe: Password123!")
        print()
        print("🚀 Vous pouvez maintenant lancer l'API:")
        print("   python manage.py dev-server")
        
    except Exception as e:
        print(f"\n❌ Erreur lors du peuplement: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()

