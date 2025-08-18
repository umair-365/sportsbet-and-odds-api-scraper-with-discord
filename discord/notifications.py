import requests
from dotenv import load_dotenv
import os
from logger.logger_setup import setup_logger

logger = setup_logger()
load_dotenv()

discord_headers = {
    "authorization": os.getenv('AUTHORIZATION')
}


def _make_notification_body(market_name, key, team_name_, latest_data, previous_data, new_match, is_every, league_name):
    every_message = ''
    if is_every:
        every_message = '@everyone'

    message_content = ''
    if new_match:
        change1 = ''
        change2 = ''
        change = ''
        odds1 = ''
        odds2 = ''

        if market_name == 'h2h':
            change = ''
            odds1 = f"\n💰 Odd: {latest_data.get('team1 h2h', 'N/A')}"
            odds2 = f"\n💰 Odd: {latest_data.get('team2 h2h', 'N/A')}"
        if market_name == 'line':
            if latest_data.get("team1 line handicap"):
                change1 = f'\n📏 Handicap: {latest_data["team1 line handicap"]}'
                odds1 = f"\n💰 Odd: {latest_data.get('team1 line', 'N/A')}"

            if latest_data.get("team2 line handicap"):
                change2 = f'\n📏 Handicap: {latest_data["team2 line handicap"]}'
                odds2 = f"\n💰 Odd: {latest_data.get('team2 line', 'N/A')}"

        if market_name == 'total' and latest_data.get('total points handicap'):
            change = f'\n📏 Handicap: {latest_data["total points handicap"]}'
            odds1 = f"\n⬆ Over: {latest_data.get('over', 'N/A')}"
            odds2 = f"\n⬇ Under: {latest_data.get('under', 'N/A')}"

        if change or odds1 or odds2:
            message_content = f"""
                    {every_message}\n🍂 NEW MATCH\n🏉 {league_name.upper()} {market_name.upper()} ━━━━━━━━━━━━━━━━━  📅{latest_data['timestamp'].date()} | 🕒{latest_data['timestamp'].time().strftime("%H:%M:%S")}\n\nMatch: {latest_data["match name"]}\nBookmaker: {latest_data['bookmaker']}\n🏆 Team 1: {latest_data['match name'].split(' vs ')[0]} {change1} {odds1}\n🏆 Team 2: {latest_data['match name'].split(' vs ')[-1]} {change2} {odds2}\n🕓 Data Timestamp {latest_data['timestamp']}"""
    else:
        team = key.split(' ')[0]
        change = ''
        key_ = ''
        if team_name_:
            team_name = f"\n🏆 {team}: {team_name_}"
        else:
            team_name = ''

        if market_name == 'line':
            key_ = 'Odds'
            if float(previous_data[f"{team} line handicap"]) == float(latest_data[f"{team} line handicap"]):
                change = f'\n📏 handicap: {previous_data["line handicap"]}'
            else:
                previous_handicap = previous_data[f"{team} line handicap"]
                latest_handicap = latest_data[f"{team} line handicap"]
                difference = latest_handicap - previous_handicap
                change = f'\n📏 Handicap: {previous_data[f"{team} line handicap"]} → {latest_data[f"{team} line handicap"]} ({difference})'

        if market_name == 'total':
            if 'over' in key:
                key_ = f'⬆ {key}'
            elif 'under' in key:
                key_ = f'⬇ {key}'

            if float(previous_data["team1 total points handicap"]) == float(latest_data["team1 total points handicap"]):
                change = f'\n📏 handicap: {previous_data["total points handicap"]}'
            else:
                previous_handicap = previous_data["team1 total points handicap"]
                latest_handicap = latest_data["team1 total points handicap"]
                difference = latest_handicap - previous_handicap
                change = f'\n📏 Handicap: {previous_data["total points handicap"]} → {latest_data["total points handicap"]} ({difference})'

        if 'handicap' in key:
            message_content = f"""
                    {every_message}\n
                    🍂ODDS UPDATE\n
                    🏉{league_name.upper()} {market_name.upper()} ━━━━━━━━━━━━━━━━━  📅{latest_data['timestamp'].date()} | 🕒{latest_data['timestamp'].time().strftime("%H:%M:%S")}\n
                    🏟️ Match: {latest_data["match name"]}\n
                    🎰 Bookmaker: {latest_data['bookmaker']}{team_name}{change}\n
                    🕓 Data Timestamp {latest_data['timestamp']}"""
        else:
            message_content = f"""
                    {every_message}\n🍂ODDS UPDATE\n🏉{league_name.upper()} {market_name.upper()} ━━━━━━━━━━━━━━━━━  📅{latest_data['timestamp'].date()} | 🕒{latest_data['timestamp'].time().strftime("%H:%M:%S")}\n🏟️ Match: {latest_data["match name"]}\n🎰 Bookmaker: {latest_data['bookmaker']}{team_name}{change}\n📉 {key_}: {previous_data[key]} → {latest_data[key]} ({get_percentage_difference(latest_data[key], previous_data[key])}%)\n🕓 Data Timestamp {latest_data['timestamp']}"""

    return message_content


def sending_messages_discord(market_type, key, latest_data, previous_data, new_match, is_every):
    league_name = latest_data['league name'].split(' ')[0].lower().split('_')[-1]
    team_name = ''
    token = ''

    if 'h2h' in market_type:
        if 'team1' in key:
            team_name = latest_data['match name'].split(' vs ')[0]
        elif 'team2' in key:
            team_name = latest_data['match name'].split(' vs ')[1]

        token = os.getenv(f'{league_name}_H2H_TOKEN'.upper())

    elif 'total' in market_type:
        team_name = ''
        token = os.getenv(f'{league_name}_TOTAL_TOKEN'.upper())

    elif 'line' in market_type:
        if 'team1' in key:
            team_name = latest_data['match name'].split(' vs ')[0]
        elif 'team2' in key:
            team_name = latest_data['match name'].split(' vs ')[1]

        token = os.getenv(f'{league_name}_LINE_TOKEN'.upper())

    message_content = _make_notification_body(
        market_type,
        key,
        team_name,
        latest_data,
        previous_data,
        new_match,
        is_every,
        league_name
    )

    if message_content:
        api_url = f'https://discord.com/api/webhooks/{token}'
        payload = {
            'content': message_content
        }
        resp = requests.post(url=api_url, headers=discord_headers, data=payload)
        if resp.ok:
            logger.info("Notification Send Successfully....")
        else:
            logger.error(f"Failed To send notification, Message: {resp.text}, Status Code: {resp.status_code}")


def get_percentage_difference(new_value, old_value):
    percentage_diff = ((float(new_value) - float(old_value)) / float(old_value)) * 100
    return round(percentage_diff, 2)
