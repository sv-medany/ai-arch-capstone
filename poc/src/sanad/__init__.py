"""Sanad: two separate services on a small shared core.

assistant/   for customers: policy answers and order status
campaigns/   for category managers: an agent that drafts campaigns
shared/      model access, security and settings; knows nothing about either service
"""
