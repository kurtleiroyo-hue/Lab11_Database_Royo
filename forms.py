from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, SubmitField
from wtforms.validators import InputRequired, Length

class ProfileForm(FlaskForm):
    display_name = StringField('Display Name', validators=[InputRequired(), Length(max=100)])
    profile_pic = FileField('Profile Picture (.jpg, .jpeg, .png)', validators=[
        FileAllowed(['jpg', 'jpeg', 'png'], 'Only .jpg, .jpeg, and .png formats are allowed!')
    ])
    submit = SubmitField('Update Profile')