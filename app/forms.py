
from flask_wtf import FlaskForm

from wtforms import (
    StringField,
    PasswordField,
    BooleanField,
    SubmitField,
    DecimalField,
    SelectField,
    DateField,
    TextAreaField
)

from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    NumberRange
)


class RegistrationForm(FlaskForm):

    username = StringField(
        "Username",
        validators=[
            DataRequired(),
            Length(min=3, max=50)
        ]
    )

    email = StringField(
        "Email Address",
        validators=[
            DataRequired(),
            Email()
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=8)
        ]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match.")
        ]
    )

    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):

    email = StringField(
        "Email Address",
        validators=[
            DataRequired(),
            Email()
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired()
        ]
    )

    remember = BooleanField("Remember Me")

    submit = SubmitField("Login")


class TransactionForm(FlaskForm):

    description = StringField(
        "Description",
        validators=[
            DataRequired(),
            Length(max=150)
        ]
    )

    amount = DecimalField(
        "Amount (R)",
        validators=[
            DataRequired(),
            NumberRange(min=0.01, message="Amount must be greater than zero.")
        ],
        places=2
    )

    transaction_type = SelectField(
        "Transaction Type",
        choices=[
            ("income", "Income"),
            ("expense", "Expense")
        ],
        validators=[
            DataRequired()
        ]
    )

    category_id = SelectField(
        "Category",
        coerce=int,
        validators=[
            DataRequired()
        ]
    )

    transaction_date = DateField(
        "Transaction Date",
        format="%Y-%m-%d",
        validators=[
            DataRequired()
        ]
    )

    submit = SubmitField("Save Transaction")


class BudgetForm(FlaskForm):

    name = StringField(
        "Budget Name",
        validators=[
            DataRequired(),
            Length(max=100)
        ]
    )

    amount = DecimalField(
        "Budget Amount (R)",
        validators=[
            DataRequired(),
            NumberRange(min=0.01)
        ],
        places=2
    )

    category_id = SelectField(
        "Category",
        coerce=int,
        validators=[
            DataRequired()
        ]
    )

    submit = SubmitField("Save Budget")
