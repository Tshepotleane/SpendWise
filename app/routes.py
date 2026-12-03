
from datetime import date
from decimal import Decimal

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from sqlalchemy import select, func

from .extensions import db
from .models import User, Category, Transaction
from .forms import RegistrationForm, LoginForm, TransactionForm


main = Blueprint("main", __name__)


# ==========================================
# DEFAULT CATEGORIES
# ==========================================

def ensure_default_categories(user):

    default_categories = [
        ("Salary", "income"),
        ("Freelance", "income"),
        ("Other Income", "income"),
        ("Food", "expense"),
        ("Transport", "expense"),
        ("Housing", "expense"),
        ("Shopping", "expense"),
        ("Utilities", "expense"),
        ("Health", "expense"),
        ("Entertainment", "expense"),
        ("Other Expense", "expense")
    ]

    existing_categories = db.session.scalars(
        select(Category).where(Category.user_id == user.id)
    ).all()

    existing_names = {
        category.name for category in existing_categories
    }

    for name, transaction_type in default_categories:

        if name not in existing_names:

            db.session.add(
                Category(
                    name=name,
                    transaction_type=transaction_type,
                    user_id=user.id
                )
            )

    db.session.commit()


# ==========================================
# HOME
# ==========================================

@main.route("/")
def index():

    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    return redirect(url_for("main.login"))


# ==========================================
# REGISTER
# ==========================================

@main.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = RegistrationForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()
        username = form.username.data.strip()

        existing_user = db.session.scalar(
            select(User).where(User.email == email)
        )

        if existing_user:

            flash(
                "An account with this email already exists.",
                "danger"
            )

            return render_template(
                "register.html",
                form=form
            )

        user = User(
            username=username,
            email=email
        )

        user.set_password(form.password.data)

        db.session.add(user)
        db.session.flush()

        ensure_default_categories(user)

        flash(
            "Your SpendWise account has been created successfully!",
            "success"
        )

        return redirect(url_for("main.login"))

    return render_template(
        "register.html",
        form=form
    )


# ==========================================
# LOGIN
# ==========================================

@main.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = LoginForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        user = db.session.scalar(
            select(User).where(User.email == email)
        )

        if user and user.check_password(form.password.data):

            login_user(
                user,
                remember=form.remember.data
            )

            flash(
                f"Welcome back, {user.username}!",
                "success"
            )

            next_page = request.args.get("next")

            if (
                next_page
                and next_page.startswith("/")
                and not next_page.startswith("//")
                and "\\" not in next_page
            ):
                return redirect(next_page)

            return redirect(url_for("main.dashboard"))

        flash(
            "Invalid email address or password.",
            "danger"
        )

    return render_template(
        "login.html",
        form=form
    )


# ==========================================
# LOGOUT
# ==========================================

@main.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash(
        "You have successfully logged out.",
        "success"
    )

    return redirect(url_for("main.login"))


# ==========================================
# DASHBOARD
# ==========================================

@main.route("/dashboard")
@login_required
def dashboard():

    ensure_default_categories(current_user)

    user_id = current_user.id
    today = date.today()

    # Calculate the beginning of this month
    month_start = date(today.year, today.month, 1)

    # Calculate the beginning of next month
    if today.month == 12:
        next_month = date(today.year + 1, 1, 1)
    else:
        next_month = date(today.year, today.month + 1, 1)

    # Total income
    total_income = db.session.scalar(
        select(
            func.coalesce(func.sum(Transaction.amount), 0)
        ).where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == "income"
        )
    )

    # Total expenses
    total_expenses = db.session.scalar(
        select(
            func.coalesce(func.sum(Transaction.amount), 0)
        ).where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == "expense"
        )
    )

    # Monthly income
    monthly_income = db.session.scalar(
        select(
            func.coalesce(func.sum(Transaction.amount), 0)
        ).where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == "income",
            Transaction.transaction_date >= month_start,
            Transaction.transaction_date < next_month
        )
    )

    # Monthly expenses
    monthly_expenses = db.session.scalar(
        select(
            func.coalesce(func.sum(Transaction.amount), 0)
        ).where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == "expense",
            Transaction.transaction_date >= month_start,
            Transaction.transaction_date < next_month
        )
    )

    # Calculate balance
    balance = (
        Decimal(str(total_income))
        - Decimal(str(total_expenses))
    )

    # Recent transactions
    recent_transactions = db.session.scalars(
        select(Transaction)
        .where(Transaction.user_id == user_id)
        .order_by(
            Transaction.transaction_date.desc(),
            Transaction.id.desc()
        )
        .limit(5)
    ).all()

    return render_template(
        "dashboard.html",
        user=current_user,
        balance=balance,
        total_income=total_income,
        total_expenses=total_expenses,
        monthly_income=monthly_income,
        monthly_expenses=monthly_expenses,
        recent_transactions=recent_transactions
    )


# ==========================================
# TRANSACTION HISTORY
# ==========================================

@main.route("/transactions")
@login_required
def transactions():

    all_transactions = db.session.scalars(
        select(Transaction)
        .where(Transaction.user_id == current_user.id)
        .order_by(
            Transaction.transaction_date.desc(),
            Transaction.id.desc()
        )
    ).all()

    return render_template(
        "transactions.html",
        transactions=all_transactions
    )


# ==========================================
# ADD TRANSACTION
# ==========================================

@main.route("/transactions/add", methods=["GET", "POST"])
@login_required
def add_transaction():

    ensure_default_categories(current_user)

    form = TransactionForm()

    categories = db.session.scalars(
        select(Category)
        .where(Category.user_id == current_user.id)
        .order_by(Category.name)
    ).all()

    form.category_id.choices = [
        (
            category.id,
            f"{category.name} ({category.transaction_type.title()})"
        )
        for category in categories
    ]

    if form.validate_on_submit():

        category = db.session.get(
            Category,
            form.category_id.data
        )

        if (
            category is None
            or category.user_id != current_user.id
            or category.transaction_type != form.transaction_type.data
        ):

            flash(
                "Please select a valid category.",
                "danger"
            )

            return render_template(
                "add_transaction.html",
                form=form,
                editing=False
            )

        transaction = Transaction(
            description=form.description.data.strip(),
            amount=form.amount.data,
            transaction_type=form.transaction_type.data,
            transaction_date=form.transaction_date.data,
            user_id=current_user.id,
            category_id=category.id
        )

        db.session.add(transaction)
        db.session.commit()

        flash(
            "Transaction added successfully!",
            "success"
        )

        return redirect(url_for("main.transactions"))

    return render_template(
        "add_transaction.html",
        form=form,
        editing=False
    )


# ==========================================
# EDIT TRANSACTION
# ==========================================

@main.route(
    "/transactions/edit/<int:transaction_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_transaction(transaction_id):

    transaction = db.session.scalar(
        select(Transaction).where(
            Transaction.id == transaction_id,
            Transaction.user_id == current_user.id
        )
    )

    if transaction is None:

        flash(
            "Transaction not found.",
            "danger"
        )

        return redirect(url_for("main.transactions"))

    categories = db.session.scalars(
        select(Category)
        .where(Category.user_id == current_user.id)
        .order_by(Category.name)
    ).all()

    form = TransactionForm(obj=transaction)

    form.category_id.choices = [
        (
            category.id,
            f"{category.name} ({category.transaction_type.title()})"
        )
        for category in categories
    ]

    if form.validate_on_submit():

        category = db.session.get(
            Category,
            form.category_id.data
        )

        if (
            category is None
            or category.user_id != current_user.id
            or category.transaction_type != form.transaction_type.data
        ):

            flash(
                "Please select a valid category.",
                "danger"
            )

            return render_template(
                "add_transaction.html",
                form=form,
                editing=True
            )

        transaction.description = form.description.data.strip()
        transaction.amount = form.amount.data
        transaction.transaction_type = form.transaction_type.data
        transaction.transaction_date = form.transaction_date.data
        transaction.category_id = category.id

        db.session.commit()

        flash(
            "Transaction updated successfully!",
            "success"
        )

        return redirect(url_for("main.transactions"))

    return render_template(
        "add_transaction.html",
        form=form,
        editing=True
    )


# ==========================================
# DELETE TRANSACTION
# ==========================================

@main.route(
    "/transactions/delete/<int:transaction_id>",
    methods=["POST"]
)
@login_required
def delete_transaction(transaction_id):

    transaction = db.session.scalar(
        select(Transaction).where(
            Transaction.id == transaction_id,
            Transaction.user_id == current_user.id
        )
    )

    if transaction is None:

        flash(
            "Transaction not found.",
            "danger"
        )

    else:

        db.session.delete(transaction)
        db.session.commit()

        flash(
            "Transaction deleted successfully.",
            "success"
        )

    return redirect(url_for("main.transactions"))
