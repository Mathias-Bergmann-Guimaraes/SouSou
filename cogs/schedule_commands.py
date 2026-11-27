from discord.ext import commands
from discord import app_commands
from views.remove_course_view import RemoveCourseView
from views.add_course_view import AddCourseView
from views.setup_view import SetupCommandView
import utils.icsUtils as icsUtils
from utils.evnt import Evnt
import discord
import os
import datetime as dt
from utils.database_utils import DataBase

# commands and embeds are separate to facilitate unit tests

class Schedule(commands.Cog):
    def __init__(self, bot, data_base: DataBase):
        self.bot = bot
        self.data_base_utils = data_base

    
    def is_dev(interaction: discord.Interaction):
        if interaction.user.id == int(os.getenv('DISCORD_DEV_ID1')):
            return True
        return False
    
    def calculate_ajusted_time(self, time:dt.datetime, user_id:int, command_delay:int) -> dt.datetime:
        user_delay = self.data_base_utils.get_user_by_id(user_id).get_new_day_delay()
        adjusted_date = time - dt.timedelta(hours=user_delay)
        return adjusted_date.date() + dt.timedelta(days=command_delay)


    def my_date(self, user_id, date: dt.date) -> discord.Embed:
        # gets courses from user in form of courseID
        courses_id = self.data_base_utils.get_all_courses_from_user(user_id=user_id)
        
        # gets all events from user for given date  
        events = []
        for courseID in courses_id:
            ics_file_path = "courses/"+self.data_base_utils.get_course_by_id(courseID).get_ics_file_path()+".ics"
            calendar = icsUtils.ICSUtils(ics_file_path)   
            events.append(calendar.get_event_by_date(date))
            
        # creats a discord embed
        embed = discord.Embed(
            title=f"Your schedule for {date.strftime('%a, %d.%m.%y')}",
        )
        
        # gets information from all the events
        all_events:list[Evnt] = []
        for event_cluster in events:
            if event_cluster:
                for event in event_cluster:
                    summary = event["SUMMARY"]
                    time = event["DTSTART"].dt
                    location = event["LOCATION"]
                    all_events.append(Evnt(time, summary, location))
        # sorts event by time
        all_events.sort(key=lambda x: x.time)    
        
        # adds events into embed
        for event in all_events:
            formatted_time = event.get_time().strftime("%H:%M")
            embed.add_field(name=event.get_summary() ,value=f"um {formatted_time}\n {event.get_location()}",inline=False)
        
        if not all_events:
            embed.add_field(name=f"Looks like there is nothing for {date.strftime('%a, %d.%m.%y')}", value=f"check if you are enlisted to the courses you want with /getmycurse \n also check if {date.strftime('%a, %d.%m.%y')} is a holliday", inline=False)

        return embed

    # /getmycourses
    def get_courses_embed(self, user_name, user_id) -> discord.Embed:
        # creates an embed
        embed = discord.Embed(title=f"{user_name} courses:")

        # gets courses from user
        courses = self.data_base_utils.get_all_courses_from_user(user_id=user_id)

        # write course names in embed
        for course in courses:
            course_name = self.data_base_utils.get_course_by_id(course).get_course_name()
            ics_file_path = "courses/"+self.data_base_utils.get_course_by_id(course).get_ics_file_path()+".ics"
            calendar = icsUtils.ICSUtils(ics_file_path)
            course_time = calendar.get_schedule()
            embed.add_field(name=course_name,value="- "+ "\n - ".join(course_time), inline=False)

        # incase user is not enlisted in any course error message
        if not courses:
            embed.add_field(name="You currently are not enlisted in any course!", value="to add a course to your schedule user /setup", inline=False)
        return embed

    @app_commands.command(name="getcourses", description="displays all courses you registered to") 
    async def get_courses(self, interaction:discord.Interaction):
        name = interaction.user.display_name
        user_id = interaction.user.id
        embed = self.get_courses_embed(name, user_id)
        await interaction.response.send_message(embed=embed)

    # /removecourse
    def remove_course_embed(self, user_id) -> discord.Embed:
        embed = discord.Embed(title="Select your courses!")
        
        # decorates embed with information about command
        embed.add_field(name="info:",
                        value="select the courses you wish to remove",
                        inline=False)
        
        # shows all courses the user registered to
        embed.add_field(name="you are currently enlisted to:",
                        value="",
                        inline=False)
        user_courses = self.data_base_utils.get_all_courses_from_user(user_id=user_id)
        for course in user_courses:
            course_name = self.data_base_utils.get_course_by_id(course).get_course_name()
            embed.add_field(name="", value=course_name, inline=False)
        if not user_courses:
            embed.add_field(name="", value="You are currently not enlisted to any course.\n user /setup to register to a course", inline=False)
        return embed

    @app_commands.command(name="removecourse", description="removes coruses from your schedule")
    async def remove_course(self, interaction: discord.Interaction):
        embed = self.remove_course_embed(interaction.user.id)
        await interaction.response.send_message(embed=embed,view=RemoveCourseView(data_base=self.data_base_utils))

    # /unimorgen
    @app_commands.command(name="unimorgen", description="displays your personalized schedule for tomorrow")
    async def my_morgen(self, interaction:discord.Interaction):
        user_id = interaction.user.id
        tomorrow = self.calculate_ajusted_time(time=dt.datetime.now(), user_id=user_id, command_delay=1)

        embed = self.my_date(user_id=user_id, date=tomorrow)
        await interaction.response.send_message(embed=embed)
    
    # /uniheute
    @app_commands.command(name="uniheute", description="displays your personlized schedule for today")
    async def my_heute(self, interaction:discord.Interaction):
        user_id = interaction.user.id
        tomorrow = self.calculate_ajusted_time(time=dt.datetime.now(), user_id=user_id, command_delay=0)

        embed = self.my_date(user_id=user_id, date=tomorrow)
        await interaction.response.send_message(embed=embed)

    # /setup
    def setup_embed(self):
        embed = discord.Embed(title="Select your courses!")
        embed.add_field(name="info:",
                        value="select your courses for the semseter for you personalized schedule.\n if you wish to remove a course please use: /removecourse",
                        inline=False)
        embed.add_field(name="default courses:",
                        value="\nLineare algebra 2\nHöhere Mathematik\n Einfuehrung in Rechnernetze\nDatenbanksysteme\nMint",
                        inline=False)
        return embed
    @app_commands.command(name="setup", description="add courses to your schedule")
    async def setup_command(self, interaction:discord.Interaction):
        embed = self.setup_embed()
        await interaction.response.send_message(embed=embed,view=SetupCommandView(data_base=self.data_base_utils))

    # /addcourse
    @app_commands.command(name="addcourse", description="adds new course to database (dev only)")
    @app_commands.check(is_dev)
    async def add_course(self, interaction:discord.Interaction):
        await interaction.response.send_modal(AddCourseView())
    @add_course.error
    async def add_course_error(self, interaction: discord.Interaction, error):
        await interaction.response.send_message("Not allowed. Please contact a dev if you wish to add a course", ephemeral=True) 
   

    # /mynewday
    def my_new_day_embed(self, user_id:int, new_day_delay) -> discord.Embed:
        embed = discord.Embed(title="New Day delay")
        # gets old new day delay
        old_delay = self.data_base_utils.get_user_by_id(user_id=user_id).get_new_day_delay()

        # sets changed new day delay
        try:
            self.data_base_utils.change_user_new_day_delay(user_id=user_id, new_day_delay=new_day_delay)
            # adds info to embed
            embed.add_field(
                name=f"Your new day now starts {new_day_delay} hours past midnight instead of {old_delay} hours",
                value="",
                inline=False)
        except:
            embed.add_field(name="invalid delay: delay must be an integer between 0-23",value="",inline=False)
        

        return embed

    @app_commands.command(name="mynewday", description="delays midnight by user specified hours")
    async def my_new_day(self, interaction: discord.Interaction, delay_in_hours: int):
        user_id = interaction.user.id
        embed = self.my_new_day_embed(user_id=user_id, new_day_delay=delay_in_hours)

        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.tree.sync()
    await bot.add_cog(Schedule(bot))