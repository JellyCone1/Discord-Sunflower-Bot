import discord
from discord.ext import commands


class Roles(commands.Cog):
    secret_role = "WPlace"

    @commands.command()
    async def assign(self, ctx: commands.Context, member: discord.Member = None):
        """
        Assigns the secret role to a mentioned member.
        Usage: s!assign @member
        """
        role = discord.utils.get(ctx.guild.roles, name=self.secret_role)
        if role is None:
            await ctx.send("Role Does not Exist")
            return
        if role > ctx.guild.me.top_role:
            await ctx.send("Role is higher or equal to my highest role!")
            return
        if member is None:
            await ctx.send("Please mention a member to assign the role to.")
            return

        await member.add_roles(role)
        await ctx.send(f"{member.mention} is now assigned to **{self.secret_role}**")

    @commands.command()
    async def remove(self, ctx: commands.Context, member: discord.Member = None):
        """
        Removes the secret role from a mentioned member.
        Usage: s!remove @member
        """
        # FIX THIS
        role = discord.utils.get(ctx.guild.roles, name=self.secret_role)
        if role is None:
            await ctx.send("Role Does not Exist")
            return
        if member.top_role >= ctx.guild.me.top_role:
            await ctx.send(
                f"Cannot remove {self.secret_role} from {member.name} because my role is lower or equal in the hierarchy."
            )
            return
        if member is None:
            await ctx.send("Please mention a member to remove the role from.")
            return
        if self.secret_role not in member.roles:
            await ctx.send(f"{member.name} does not have {self.secret_role} role.")
            return

        await member.remove_roles(role)
        await ctx.send(f"**{self.secret_role}** role has been removed from {member.mention}.")

    @commands.command()
    @commands.has_role(secret_role)
    async def secret(self, ctx):
        await ctx.send("Welcome to the Club!")

    @secret.error
    async def secret_error(self, ctx, error):
        if isinstance(error, commands.MissingRole):
            await ctx.send("You Do not have permission to do that!")


async def setup(bot):
    await bot.add_cog(Roles())
