import os
import pandas as pd
from discord.notifications import sending_messages_discord
from logger.logger_setup import setup_logger

logger = setup_logger()


def get_changed_keys(previous_data, latest_data):
    changed_values = list()
    skip_keys = {'match name', 'date', 'time', 'league name', 'bookmaker', 'timestamp'}
    for key in latest_data.keys():
        if key not in skip_keys and previous_data.get(key, '') and latest_data.get(key, '') and float(previous_data.get(key, 0)) != float(latest_data.get(key, 0)):
            changed_values.append(key)

    return changed_values


def check_file_exists(path, market_type, bookmaker, match_name):
    return os.path.exists(f'{path}/{market_type}/{bookmaker}/{match_name}')


def fetch_difference_within_threshold(new_data, old_data, key, type):
    difference = None
    if 'nrl' in type:
        if 'handicap' in key:
            abs_difference = abs(float(str(new_data[key]).split('.')[0]) - float(str(old_data[key]).split('.')[0]))
            if (int(str(new_data[key]).split('.')[0]) % 2 == 0 and abs_difference >= 1) or (abs_difference >= 2):
                difference = float(new_data[key]) - float(old_data[key])
        else:
            if abs(float(new_data[key]) - float(old_data[key])) >= 0.5:
                difference = float(new_data[key]) - float(old_data[key])
    else:
        if 'handicap' in key:
            abs_difference = abs(float(str(new_data[key]).split('.')[0]) - float(str(old_data[key]).split('.')[0]))
            if abs_difference >= 3:
                difference = float(new_data[key]) - float(old_data[key])
        else:
            if abs(float(new_data[key]) - float(old_data[key])) >= 0.5:
                difference = float(new_data[key]) - float(old_data[key])

    return difference


def check_match_exist_and_send_notification(match_data, round_value):
    logger.info(f"checking for new data for {match_data}")
    latest_data = match_data[0]
    league_name = latest_data['league name']
    league_name_folder = league_name.split('_')[-1].lower() if '_' in league_name else league_name.split(' ')[0].lower()
    folder_name = f'./csv files/{league_name_folder}'
    if round_value:
        match_file_name = f"{latest_data['match name']} - Round {round_value} {latest_data['date'].replace('/', '-') + ' ' + latest_data['time'].replace(':', '')}.csv"
    else:
        match_file_name = f"{latest_data['match name']} {latest_data['date'].replace('/', '-') + ' ' + latest_data['time'].replace(':', '')}.csv"

    # check for h2h file
    h2h_file = check_file_exists(folder_name, 'h2h', latest_data['bookmaker'], match_file_name)
    df = pd.DataFrame(match_data)
    df = df.drop(columns=['over', 'under', 'team1 line handicap', 'team2 line handicap', 'team1 line', 'team2 line', 'team1 total points handicap', 'team2 total points handicap'], errors='ignore')
    if not h2h_file:
        logger.info(f"New File Create for h2h {match_file_name}")
        os.makedirs(f'{folder_name}/h2h/{latest_data["bookmaker"]}', exist_ok=True)
        sending_messages_discord('h2h', '', latest_data, {}, True, False)
        df.to_csv(f'{folder_name}/h2h/{latest_data["bookmaker"]}/{match_file_name}', index=False, encoding='utf-8-sig')
    else:
        old_df = pd.read_csv(f'{folder_name}/h2h/{latest_data["bookmaker"]}/{match_file_name}', on_bad_lines='skip')
        old_data = old_df.iloc[-1].to_dict()
        new_data = df.iloc[0].to_dict()
        keys = get_changed_keys(new_data, old_data)
        if keys:
            logger.info(f"Odds are updated for line {match_file_name}")
            for key in keys:
                difference = fetch_difference_within_threshold(new_data, old_data, key, league_name_folder)
                if difference:
                    sending_messages_discord('h2h', key, new_data, old_data, False, True)
                else:
                    sending_messages_discord('h2h', key, new_data, old_data, False, False)

                df = pd.concat([old_df, df])
                df.to_csv(f'{folder_name}/h2h/{latest_data["bookmaker"]}/{match_file_name}', index=False, encoding='utf-8-sig')

    # check for total file
    total_file = check_file_exists(folder_name, 'total', latest_data["bookmaker"], match_file_name)
    df = pd.DataFrame(match_data)
    df = df.drop(columns=['team1 line handicap', 'team2 line handicap', 'team1 line', 'team2 line', 'team1 h2h', 'team2 h2h'], errors='ignore')
    if not total_file:
        logger.info(f"New File Create for total {match_file_name}")
        os.makedirs(f'{folder_name}/total/{latest_data["bookmaker"]}', exist_ok=True)
        sending_messages_discord('total', '', latest_data, {}, True, False)
        df.to_csv(f'{folder_name}/total/{latest_data["bookmaker"]}/{match_file_name}', index=False, encoding='utf-8-sig')
    else:
        old_df = pd.read_csv(f'{folder_name}/total/{latest_data["bookmaker"]}/{match_file_name}', on_bad_lines='skip')
        old_data = old_df.iloc[-1].to_dict()
        new_data = df.iloc[0].to_dict()
        keys = get_changed_keys(new_data, old_data)
        if keys:
            final_keys = list()
            for i in keys:
                if 'handicap' in i and 'team1' in i and 'over' not in keys:
                    final_keys.append(i)
                elif 'handicap' in i and 'team2' in i and 'under' not in keys:
                    final_keys.append(i)
                elif 'handicap' not in i:
                    final_keys.append(i)

            keys = final_keys

            logger.info(f"Odds are updated for line {match_file_name}")
            for key in keys:
                difference = fetch_difference_within_threshold(new_data, old_data, key, league_name_folder)
                if difference:
                    sending_messages_discord('total', key, new_data, old_data, False, True)
                else:
                    sending_messages_discord('total', key, new_data, old_data, False, False)

                df = pd.concat([old_df, df])
                df.to_csv(f'{folder_name}/total/{latest_data["bookmaker"]}/{match_file_name}', index=False, encoding='utf-8-sig')

    # check for line file
    line_file = check_file_exists(folder_name, 'line', latest_data["bookmaker"], match_file_name)
    df = pd.DataFrame(match_data)
    df = df.drop(columns=['over', 'under', 'team1 total points handicap', 'team2 total points handicap', 'team1 h2h', 'team2 h2h'], errors='ignore')
    if not line_file:
        logger.info(f"New File Create for line {match_file_name}")
        os.makedirs(f'{folder_name}/line/{latest_data["bookmaker"]}', exist_ok=True)
        sending_messages_discord('line', '', latest_data, {}, True, False)
        df.to_csv(f'{folder_name}/line/{latest_data["bookmaker"]}/{match_file_name}', index=False, encoding='utf-8-sig')
    else:
        old_df = pd.read_csv(f'{folder_name}/line/{latest_data["bookmaker"]}/{match_file_name}', on_bad_lines='skip')
        old_data = old_df.iloc[-1].to_dict()
        new_data = df.iloc[0].to_dict()
        keys = get_changed_keys(new_data, old_data)
        if keys:
            final_keys = list()
            for i in keys:
                if 'handicap' in i and i.strip(' handicap') not in keys:
                    final_keys.append(i)
                elif 'handicap' not in i:
                    final_keys.append(i)

            keys = final_keys

            logger.info(f"Odds are updated for line {match_file_name}")
            for key in keys:
                difference = fetch_difference_within_threshold(new_data, old_data, key, league_name_folder)
                if difference:
                    sending_messages_discord('line', key, new_data, old_data, False, True)
                else:
                    sending_messages_discord('line', key, new_data, old_data, False, False)

                df = pd.concat([old_df, df])
                df.to_csv(f'{folder_name}/line/{latest_data["bookmaker"]}/{match_file_name}', index=False, encoding='utf-8-sig')

