import discord
from utils.database_utils import DataBase
from database.course import Course
import sqlite3

class SetupCommandView(discord.ui.View):
    def __init__(self, data_base: DataBase):
        super().__init__(timeout=None)
        self.data_base = data_base

        # all courses with their course_id
        self.course_buttons = {
            "Default": [187000, 2424519, 186800, 24516, 32231],
            "Algo": [24500],
            "Proseminar": [2400105],
            "SWT": [24518],
            "Mint": [32231],
            "La II": [187000],
            "Datenbanken": [24516],
            "HM": [186800],
            "Rechnernetze": [2424519],
        }
        self.answer_embed = discord.Embed(title=f"Course Registration")
        
        # generates all buttons
        for label in self.course_buttons:
            self.add_item(self.create_buttons(label=label))
        
    def button_embed(self, label: str, user_id: int, user_name):
        answer_embed = discord.Embed(title=f"Course Registration")
        # adds user to database if not already in it
        if not self.data_base.user_exists(user_id=user_id):
            self.data_base.insert_data_to_user(user_id=user_id)
            answer_embed.add_field(name=f"Added {user_name} to database", value="", inline=False)

        for course_id in self.course_buttons[label]:    # for loop because of default
            # tries to add user to course. if user is already in it tells user
            try:
                course = self.data_base.insert_data_to_course_user(course_id=course_id, user_id=user_id)
                answer_embed.add_field(
                    name=f"Successfully added {user_name} to {course.get_course_name()}",
                    value="",
                    inline=False
                )
            except sqlite3.IntegrityError:
                course = self.data_base.get_course_by_id(course_id=course_id)
                answer_embed.add_field(
                    name=f"{user_name} is already in {course.get_course_name()}",
                    value="",
                    inline=False
                )
        return answer_embed

    def create_buttons(self, label: str):
        async def callback(interaction: discord.Interaction):
            user_id = interaction.user.id
            user_name = interaction.user.display_name
            self.answer_embed.clear_fields()

            embed = self.button_embed(label=label, user_id=user_id, user_name=user_name)

            await interaction.response.send_message(embed=embed, ephemeral=True)

        # creates buttons
        button = discord.ui.Button(label=label)
        button.callback = callback
        return button
