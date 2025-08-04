import requests
from dotenv import load_dotenv
import os
from logger.logger_setup import setup_logger

logger = setup_logger()

load_dotenv()

discord_headers = {
    "authorization": os.getenv('AUTHORIZATION')
}


def _make_notification_body(market_name, key, team_name, latest_data, previous_data, difference_value, new_match):
    if new_match:
        change = ''
        odds1 = ''
        odds2 = ''

        if market_name == 'h2h':
            change = ''
            odds1 = f"Odd: {latest_data['team1 h2h']}"
            odds2 = f"Odd: {latest_data['team2 h2h']}"
        if market_name == 'line' and latest_data.get("line handicap"):
            change = f'\n🔄 Handicap: {latest_data["line handicap"]}'
            odds1 = f"Odd: {latest_data['team1 line']}"
            odds2 = f"Odd: {latest_data['team2 line']}"
        if market_name == 'total' and latest_data.get('total points handicap'):
            change = f'\n🔄 Handicap: {latest_data["total points handicap"]}'
            odds1 = f"Over: {latest_data['over']}"
            odds2 = f"Under: {latest_data['under']}"

        if change or odds1 or odds2:
            message_content = f"""
                    🍂 NEW MATCH - {latest_data["league name"].split(" ")[0]}
                    
                    
                    🏟️ Match: {latest_data["match name"]}
                    🧾 Market: {market_name}
                    🎰 Bookmaker: {latest_data['bookmaker']}
                    🏟️ Team name1: {latest_data['match name'].split(' vs ')[0]} {change}
                    📉 {odds1}                
                    🏟️ Team name2: {latest_data['match name'].split(' vs ')[-1]} {change}
                    📉 {odds2}
                    ⏰ Timestamp: {latest_data["timestamp"]}"""
    else:
        change = ''
        if team_name:
            team_name = f"Team name: {team_name}"
        else:
            team_name = ''

        if market_name == 'line':
            if previous_data["line handicap"] == latest_data["line handicap"]:
                change = f'\n🔄 handicap: {previous_data["line handicap"]}'
            else:
                change = f'\n🔄 Change: {previous_data["line handicap"]} → {latest_data["line handicap"]}'
        if market_name == 'total':
            if previous_data["total points handicap"] == latest_data["total points handicap"]:
                change = f'\n🔄 handicap: {previous_data["total points handicap"]}'
            else:
                change = f'\n🔄 Change: {previous_data["total points handicap"]} → {latest_data["total points handicap"]}'

        message_content = f"""
        🍂 ODDS UPDATE - {latest_data["league name"].split(" ")[0]}
        
        
        🏟️ Match: {latest_data["match name"]}
        🧾 Market: {market_name}
        🎰 Bookmaker: {latest_data['bookmaker']}
        🏟️ {team_name} {change}
        📉 Odd: {previous_data[key]} → {latest_data[key]} ({difference_value}%)
        ⏰ Timestamp: {latest_data["timestamp"]}"""

    return message_content


def sending_messages_discord(market_type, key, latest_data, previous_data, differnce_value, new_match):
    league_name = latest_data['league name'].split(' ')[0].lower()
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
        differnce_value,
        new_match
    )

    if message_content:
        api_url = f'https://discord.com/api/v9/channels/{token}/messages'
        payload = {
            'content': message_content
        }
        resp = requests.post(url=api_url, headers=discord_headers, data=payload)
        if resp.status_code == 200:
            logger.info("Notification Send Successfully....")
        else:
            logger.error(f"Failed To send notification, Message: {resp.text}, Status Code: {resp.status_code}")
