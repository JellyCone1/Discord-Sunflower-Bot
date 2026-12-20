import discord

from uma.characters import get_character


class CharacterIndexView(discord.ui.View):
    def __init__(self, data, per_page=24):
        super().__init__(timeout=120)

        self.data = data
        self.per_page = per_page
        self.page = 0
        self.max_page = (len(data) - 1) // per_page

    def get_embed(self):
        start = self.page * self.per_page
        end = start + self.per_page

        embed = discord.Embed(
            title="🌻 Character Index",
            description="List of available characters",
            color=discord.Color.gold(),
        )

        for name, web_id in self.data[start:end]:
            embed.add_field(name=name, value=f"`{web_id}`", inline=True)

        embed.set_footer(
            text=f"Page {self.page + 1}/{self.max_page + 1} • {len(self.data)} characters"
        )

        return embed

    async def update_message(self, interaction):
        self.previous_button.disabled = self.page == 0
        self.next_button.disabled = self.page == self.max_page

        await interaction.response.edit_message(embed=self.get_embed(), view=self)

    @discord.ui.button(label="Previous", emoji="◀️", style=discord.ButtonStyle.secondary)
    async def previous_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.page -= 1
        await self.update_message(interaction)

    @discord.ui.button(label="Next", emoji="▶️", style=discord.ButtonStyle.secondary)
    async def next_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.page += 1
        await self.update_message(interaction)


class CharacterView(discord.ui.View):
    def __init__(self, web_id=None):
        super().__init__()
        self.web_id = web_id
        self.refresh.disabled = web_id is not None

    async def get_embed(self):
        character = await get_character(1, self.web_id)
        if not character:
            return discord.Embed(title="Character not found")
        name_en, name_jp, _, image, _ = character
        embed = discord.Embed(title=name_en, description=name_jp, color=0xFF00FF)
        embed.set_image(url=image)
        return embed

    @discord.ui.button(label="", style=discord.ButtonStyle.primary, emoji="🔄")
    async def refresh(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=await self.get_embed(), view=self)
