# -*- coding: utf-8 -*-
"""
Created on Tue Jan 28 12:22:12 2025

@author: roman
"""

import streamlit as st
import pandas as pd
from openai import OpenAI
import openai
import os
from faker import Faker
import random
#shorthard to reduce typing:
ss=st.session_state
fake = Faker()


OPENAI_API_KEY = st.secrets["API_KEY"]
OpenAI.api_key = os.getenv('OPENAI_API_KEY')
client = OpenAI(api_key = OPENAI_API_KEY)


#Initializing session states
#default model gpt-4o-mini
if "ai_model" not in ss:
    ss["ai_model"]="gpt-4o-mini"
if "bots" not in ss:
    ss["bots"]=[]
if "tabs" not in ss:
    ss["tabs"]=[]
if "messages" not in ss:
   ss.messages = []
if "brigList" not in ss:
   ss.brigList = []
if "capList" not in ss:
   ss.capList = []
if "privList" not in ss:
   ss.privList = []



st.title("Souls Chatroom")
st.write("Brigadiers will talk to you. Set their instructions as a wrapper for their personality. You can specify topics and their sentiment towards them.")
st.write("For example, you can write: ")
#Page Layout
cols = st.columns(2)
st.set_page_config(layout="wide")


def analyze_opinion():
    #get latest user message and extract interest keywords + sentiment analysis, then populate dataframe.
    if "opinionDB" not in ss:
         ss["opinionDB"]=[]

    #We only care about sentiment analysis of the users opinion, not the bot's
    ss.last_user_msg=ss.messages[-1]
    
    with st.chat_message("assistant"):
        #Reset opinion for a new user opinion
        opinion=""
        #API call to System role to extract a sentiment analysis from user's input
        user_opinion=client.chat.completions.create(
            model=ss["ai_model"],
            messages=[
                {"role": "system", "content":"Your task is to determine the category of the users input opinion and perform a sentiment analysis. Output a dictionary containing the topic and the users feelings about it as negative, positive, or neutral. Include a percentage certainty about your analysis."},
                {"role": "user", "content": str(ss.last_user_msg)}
            ],
            stream=True,
        )
        opinion = st.write_stream(user_opinion)
        #st.session_state.opinionDB.append({opinion})
        #st.write(opinion)ß

with cols[0]:
   # Container for chat box, display messages
    response_container = st.container(height=400)
    with response_container:
        for message in ss.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"]) 
    input_container = st.container()

    if prompt := st.chat_input("State an opinion"):
        ss.messages.append({"role": "user", "content": prompt})
        with response_container:
            st.chat_message("user").markdown(prompt)

        analyze_opinion()

        for bot in ss.bots:
            if bot["Rank"]=="Brigadier":
                with response_container:
                    with st.chat_message("assistant"):
                        full_r=""
                        response=client.chat.completions.create(
                            model=bot["Model"],
                            messages=[
                                {"role": "system", "content":"You are a "+str(bot["Gender"])+ " born in "+str(bot["Birthday"])+" from " + str(bot["Country"])+". You have been given the instructions: "+str(bot["Instructions"])},
                                {"role": "user", "content":str(ss.last_user_msg)}
                                 #str(prompt)} for m in st.session_state.messages],
                            ],
                            #stream=True,
                            #stream_options={"include_usage": True}
                        )
                        full_r = st.markdown(response.choices[0].message.content)
                bot["Usage"].append(response.usage)
                ss.messages.append({"role": "assistant", "content": full_r})
 

#Seperate ranks into new lists. Dynamic tabs of the upper Rank bots
ss.brigList=list(bot["First Name"]+" "+bot["Last Name"] for bot in ss.bots if bot["Rank"]=="Brigadier")
ss.capList=list(bot["First Name"]+" "+bot["Last Name"] for bot in ss.bots if bot["Rank"]=="Captain")
ss.privList=list(bot["First Name"]+" "+bot["Last Name"] for bot in ss.bots if bot["Rank"]=="Private")


@st.dialog('Generate Soul')
def make_soul(r):
    with st.form(key='my_form'):
        rank = r
        f_name = st.text_input(label='Enter a First Name')
        l_name = st.text_input(label='Enter a Last Name')
        gender = st.selectbox('Select a Gender', ["Male","Female"])
        country = st.text_input(label='Enter a Country')
        birthday = st.date_input('Select a Birthday',value=None, min_value="1945-01-01", max_value="2017-01-31")
        if r=="Brigadier":
            instructions = st.text_input(label='Enter Character Prompt')
            model = st.selectbox("Select a model", ["gpt-5-nano", "o4-mini","gpt-3.5-turbo"])
        if r=="Captain":
            if len(ss.brigList)>0:
                owner = st.selectbox("Select a Brigadier", list(ss.brigList))
        if r=="Private":
            if len(ss.capList)>0:
                owner = st.selectbox("Select a Captain",list(ss.capList))

        # when user click the submit button
        submit_button = st.form_submit_button(label='Create Bot')

        if submit_button:
            new_bot = {"Rank": rank,
                       "First Name": f_name or fake.first_name(),
                       "Last Name": l_name or fake.last_name(),
                       "Gender": gender or fake.random_element(elements=("Male", "Female")),
                       "Country": country or fake.country(),
                       "Birthday": birthday or fake.date_of_birth(minimum_age=18, maximum_age=80),
                       #"Politics": politics or random.choice(['Right','Left'])
                       }
            if rank=="Captain" or rank=="Private":
                new_bot["Owner"]=owner
            elif rank=="Brigadier":
                new_bot["Instructions"]=instructions
                new_bot["Model"]=model
                new_bot["Usage"]=[]
            ss.bots.append(new_bot)
            st.success('Bot Created Successfully!')
            st.rerun()


with cols[1]:
    bot_list_container = st.container(height=400)
    with bot_list_container:
        st.write(ss.bots)
    b_cols= st.columns(3)
    with b_cols[0]:
        if st.button("New Brigadier"):
            make_soul("Brigadier")
    with b_cols[1]:
        if st.button("New Captain"):
            make_soul("Captain")
    with b_cols[2]:
        if st.button("New Private"):
            make_soul("Private")


if len(ss.brigList)>0:
    ss.brigTabs = st.tabs(ss.brigList)
    for i, tab in enumerate(ss.brigTabs):
        with tab:
            #match = st.write(ss.brigList[i].split()[0])
            for b in ss.bots:
                if b["First Name"]==ss.brigList[i].split()[0] and b["Last Name"]==ss.brigList[i].split()[1]:
                    #st.write(b)
                    match=b
            #match=(b for b in ss.bots if b["First Name"]==ss.brigList[i].split()[0] and b["Last Name"]==ss.brigList[i].split()[1])
            #match = v for v in ss.bots if v['First Name']== ss.brigList[i].split()[0]
            st.write(ss.brigList[i]+" is a Brigadier. They have been given the instructions: "+match["Instructions"])
            #ss.brigList=list(bot["First Name"]+" "+bot["Last Name"] for bot in ss.bots if bot["Rank"]=="Brigadier")
            for cap in ss.bots:
                if cap["Rank"]=="Captain":
                    if cap["Owner"]==ss.brigList[i]:
                        st.write(ss.brigList[i]+" owns the captains:")
                        st.write(cap)
#If not assigned to higher bot:
#Default Captain behavior

#Default Private behavior