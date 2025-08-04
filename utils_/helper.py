import os
import pandas as pd
from discord.notifications import sending_messages_discord
from logger.logger_setup import setup_logger

logger = setup_logger()


def get_changed_keys(previous_data, latest_data):
    changed_values = list()
    skip_keys = {'match name', 'date', 'time', 'sports name', 'bookmaker', 'timestamp'}
    for key in latest_data.keys():
        if key not in skip_keys and str(previous_data[key]) != str(latest_data[key]) and 'handicap' not in key:
            changed_values.append(key)

    return changed_values


def check_file_exists(path, market_type, match_name):
    return os.path.exists(f'{path}/{market_type}/{match_name}')


def fetch_difference_within_threshold(new_data, old_data, key):
    if 'handicap' not in key:
        difference = float(new_data[key]) - float(old_data[key])
        if (abs(difference) >= 1.0 and 'line' in key) or abs(difference) >= 0.05:
            return difference

    return 0


def check_match_exist_and_send_notification(match_data, round_value):
    logger.info(f"checking for new data for {match_data}")
    latest_data = match_data[0]
    league_name = latest_data['league name']
    league_name_folder = league_name.split('_')[-1].lower() if '_' in league_name else league_name.split(' ')[0].lower()
    folder_name = f'./csv files/{league_name_folder}'
    if round_value:
        match_file_name = f"{latest_data['match name']} - Round {round_value}.csv"
    else:
        match_file_name = f"{latest_data['match name']}.csv"

    # check for h2h file
    h2h_file = check_file_exists(folder_name, 'h2h', match_file_name)
    df = pd.DataFrame(match_data)
    df = df.drop(columns=['over', 'under', 'line handicap', 'team1 line', 'team2 line', 'total points handicap'], errors='ignore')
    if not h2h_file:
        os.makedirs(f'{folder_name}/h2h', exist_ok=True)
        sending_messages_discord('h2h', '', latest_data, {}, 0, True)
        df.to_csv(f'{folder_name}/h2h/{match_file_name}', index=False, encoding='utf-8-sig')
    else:
        old_df = pd.read_csv(f'{folder_name}/h2h/{match_file_name}', on_bad_lines='skip')
        old_data = old_df.iloc[-1].to_dict()
        new_data = df.iloc[0].to_dict()
        keys = get_changed_keys(new_data, old_data)
        if keys:
            for key in keys:
                difference = fetch_difference_within_threshold(new_data, old_data, key)
                if difference:
                    sending_messages_discord('h2h', key, new_data, old_data, difference, False)
                    df = pd.merge(old_df, df)
                    df.to_csv(f'{folder_name}/h2h/{match_file_name}', index=False, encoding='utf-8-sig')

    # check for total file
    total_file = check_file_exists(folder_name, 'total', match_file_name)
    df = pd.DataFrame(match_data)
    df = df.drop(columns=['line handicap', 'team1 line', 'team2 line', 'team1 h2h', 'team2 h2h'], errors='ignore')
    if not total_file:
        os.makedirs(f'{folder_name}/total', exist_ok=True)
        sending_messages_discord('total', '', latest_data, {}, 0, True)
        df.to_csv(f'{folder_name}/total/{match_file_name}', index=False, encoding='utf-8-sig')
    else:
        old_df = pd.read_csv(f'{folder_name}/total/{match_file_name}', on_bad_lines='skip')
        old_data = old_df.iloc[-1].to_dict()
        new_data = df.iloc[0].to_dict()
        keys = get_changed_keys(new_data, old_data)
        if keys:
            for key in keys:
                difference = fetch_difference_within_threshold(new_data, old_data, key)
                if difference:
                    sending_messages_discord('total', key, new_data, old_data, difference, False)
                    df = pd.merge(old_df, df)
                    df.to_csv(f'{folder_name}/total/{match_file_name}', index=False, encoding='utf-8-sig')

    # check for line file
    line_file = check_file_exists(folder_name, 'line', match_file_name)
    df = pd.DataFrame(match_data)
    df = df.drop(columns=['over', 'under', 'total points handicap', 'team1 h2h', 'team2 h2h'], errors='ignore')
    if not line_file:
        os.makedirs(f'{folder_name}/line', exist_ok=True)
        sending_messages_discord('line', '', latest_data, {}, 0, True)
        df.to_csv(f'{folder_name}/line/{match_file_name}', index=False, encoding='utf-8-sig')
    else:
        old_df = pd.read_csv(f'{folder_name}/line/{match_file_name}', on_bad_lines='skip')
        old_data = old_df.iloc[-1].to_dict()
        new_data = df.iloc[0].to_dict()
        keys = get_changed_keys(new_data, old_data)
        if keys:
            for key in keys:
                difference = fetch_difference_within_threshold(new_data, old_data, key)
                if difference:
                    sending_messages_discord('line', key, new_data, old_data, difference, False)
                    df = pd.merge(old_df, df)
                    df.to_csv(f'{folder_name}/line/{match_file_name}', index=False, encoding='utf-8-sig')



