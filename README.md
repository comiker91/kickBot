# Kick.com Python Client

Client to use the Kick.com API and the Chat.
This repo is under development and not ready to use. 

## Packages Used

To develop i used Python 3.9.13 the packages used are:

 - requests to handle the api calls
 - websocket-client to interact with the Kick.com chat websockets


## Installation
To install and use the code you have to install the requirements.txt via pip

    pip install -r requirements.txt


## Usage

The chatroom is no longer hardcoded. Set **one** of these environment variables:

| Variable | Meaning |
|--|--|
| `KICK_CHATROOM_ID` | numeric chatroom ID (`chatroom.id` from `https://kick.com/api/v2/channels/USERNAME`) |
| `KICK_CHANNEL` | channel slug, the chatroom ID is resolved automatically |

    KICK_CHANNEL=xqc python main.py

Kick moved its chat to new Pusher credentials (the 2023 key `eb1d5f283081a78b932c` is dead, see issue #1).
The client now fetches the current app key and cluster at start from
`https://web.kick.com/api/v1/realtime/connection` and subscribes to `chatrooms.<id>.v2`.
Optional overrides: `KICK_PUSHER_KEY`, `KICK_PUSHER_CLUSTER`.

To use the client you have to create a BaseClient (*main.py*):

> from  src.client.baseclient  import  BaseClient
> 
> bc = BaseClient().get_client()

After creating an client you can start the client with

> bc.run_forever(dispatcher=rel, reconnect=5)

If the client is connected and an message is send in the websocket, the client creat an Message Class. See on Message Class below.

You can now call a class you want Like in this repo the *src/messagehandler/commands.py* Commands Class.


# Classes

Description the Classes

## Message

|Name| Descriptoion |
|--|--|
| message | message send |
| messageID | ID of the message |
| messagecontent | the message of the user |
| role | role of the sender (`broadcaster`/`moderator` badge in v2) |
| isMod | bool sender is mod or not |
| username | sender username (v2) |
| chatroom_id | id of the chatroom |
| created_at | date send the message |

Unused

|Name| Descriptoion |
|--|--|
|type|message type|
|replied_to|replay to message|
|link_preview|preview of a link|
|optional_message|Unknow|


## Tests

    python -m unittest discover -s tests -t . -v
