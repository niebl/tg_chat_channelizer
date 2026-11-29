import argparse
import json

class Message:
    def __init__(self, tid, body, reply_to_message_id=None, replies=None):
        self.id = tid
        self.body = body
        self.reply_to_message_id = reply_to_message_id
        self.replies = replies if replies is not None else []

    def __str__(self):
        return self.__str_indent__(0)

    def __str_indent__(self, indent):
        indentation = "    " * indent
        nested_indentation = "    " * (indent + 1)
        replies_str = "\n".join(
            nested_indentation + reply.__str_indent__(indent + 1).lstrip()
            for reply in self.replies
        )
        return (
            f"{indentation}id: {self.id}, n_replies:{len(self.replies)}, "
            f"message: {self.body.get('text', '')},\n"
            f"{nested_indentation}replies: {replies_str if replies_str else '[]'}"
        )

    def get(self, key, default=None):
        return self.body.get(key, default)

    def search_reply(self, reply_id):
        for reply in self.replies:
            if reply.id == reply_id:
                return reply
        return None

    def search_reply_recursive(self, reply_id):
        for reply in self.replies:
            if reply.id == reply_id:
                return reply
            else:
                found = reply.search_reply_recursive(reply_id)
                if found:
                    return found
        return None

class Topic(Message):
    def __init__(self, tid, body, replies=None):
        super().__init__(tid, body, replies=replies)

def create_markdown_of_topic(topic):
    replies_str = "\n".join(
        message_to_markdown(reply, 1)
        for reply in topic.replies
    )
    return (
        f"# Topic: {topic.body.get('title', 'Unnamed')} \n\n"
        f"n_replies: {len(topic.replies)} \n\n"
        f"created by: **{topic.body.get('actor', 'Unknown')}** \n\n"
        f"{replies_str if replies_str else '> []'}"
    )

def message_to_markdown(message, indent=1):
    comment_indentation = "> " * indent
    nested_indentation = "> " * (indent + 1)

    if isinstance(message.body.get("text"), str):
        message_text = message.body["text"]
    else:
        message_text = str(message.body.get("text", ""))
    message_text = message_text.replace("\n", f"\n{comment_indentation}")

    nested_replies = "\n".join(
        message_to_markdown(reply, indent + 1)
        for reply in message.replies
    )
    attachment = None
    if message.body.get("file", None):
        attachment = f"{comment_indentation}Attached file: {message.body['file']}\n{comment_indentation}\n"
    if message.body.get("photo", None):
        attachment = f"{comment_indentation}Attached file: {message.body['photo']}\n{comment_indentation}\n"

    result = (
        f"{comment_indentation}--------------------------\n{comment_indentation}\n"
        f"{comment_indentation}from: **{message.body.get('from', 'Unknown')}**, at **{message.body.get('date', 'Unknown')}**\n"
        f"{comment_indentation}id: {message.id}, n_replies: {len(message.replies)}\n{comment_indentation}\n"
        f"{comment_indentation}--------------------------\n{comment_indentation}\n"
        f"{comment_indentation}{message_text if message_text else '_No text_'}\n{comment_indentation}\n"
    )
    if attachment:
        result += f"{attachment}"
    if nested_replies:
        result += (
            f"{comment_indentation}Replies:\n{nested_indentation}\n"
            f"{nested_replies}"
        )
    else:result += f"{comment_indentation}--------------------------\n{comment_indentation}"
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-i", "--input", help="JSON input file", default="export.json")
    parser.add_argument("-o", "--output", help="Output directory", default="output")
    args = parser.parse_args()

    #read input JSON file
    with open(args.input, "r") as f:
        data = json.load(f)
    
    topics = []
    current_topic = None

    for message in data["messages"]:
        if message["type"] == "service":
            # new topic "action": "topic_created"
            if message.get("action") == "topic_created":
                current_topic = Topic(
                    tid=message["id"],
                    body=message
                )
                topics.append(current_topic)

        if message.get("type") == "message":
            reply_id = message.get("reply_to_message_id", None)
            if not reply_id:
                if current_topic is not None:
                    current_topic.replies.append(Message(
                        tid=message["id"],
                        body=message
                    ))
            #nested search of topic for id
            else:
                # Replies to the topic creation message belong directly to the topic.
                if current_topic is not None and reply_id == current_topic.id:
                    current_topic.replies.append(Message(
                        tid=message["id"],
                        body=message
                    ))
                    continue

                for topic in topics:
                    if topic.id == reply_id:
                        topic.replies.append(Message(
                            tid=message["id"],
                            body=message
                        ))
                        break

                    reply = topic.search_reply_recursive(reply_id)
                    if reply:
                        reply.replies.append(Message(
                            tid=message["id"],
                            body=message
                        ))
                        break

    for topic in topics:

        markdown = create_markdown_of_topic(topic)
        title = topic.body.get("title", "Unnamed")
        #escape characters from filename
        title = "".join(c for c in title if c.isalnum() or c in (" ", "_", "-")).rstrip()
        #save to file
        with open(f"{args.output}/topic_{title}.md", "w") as f:
            f.write(markdown)


if __name__ == "__main__":
    main()