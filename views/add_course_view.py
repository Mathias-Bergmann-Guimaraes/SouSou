import discord
from discord import ui
from utils.database_utils import DataBase
# This class represents the ui element of the addCourse command
class AddCourseView(ui.Modal, title="Add Course"):    
    def __init__(self, data_base: DataBase):
        super().__init__(title="Add")

        self.data_base = data_base
        self.course_id = ui.TextInput(label="course Nr.")
        self.name = ui.TextInput(label="Name")
        self.ics_file_name = ui.TextInput(label="isc File name")

        # Add inputs to modal
        self.add_item(self.course_id)
        self.add_item(self.name)
        self.add_item(self.ics_file_name)


    async def on_submit(self, interaction: discord.Interaction): 
        self.data_base.insert_data_to_course(
            int(self.course_id.value),
            self.name.value,
            self.ics_file_name.value,
        )
        await interaction.response.send_message(f"Added course: {self.name.value}", ephemeral=True)

    