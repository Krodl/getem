# Goal
Your goal is to come up with a plan to create an aesthetically pleasing Python Textual TUI tool that can be used by the Philadelphia DSA to identify the owner of and other information of a building address by using various tools to help tenant organizers power map different buildings and determine if they would like to persue a campaign on the building.

Break the plan up into multiple deliverables based on the step of the plan. For example, step 1 could be to build a TUI that can retrieve the owner provided an address with a good UX experience.

# User experience
Provide a simple yet fluid and well thought out user experience.

# Critical Information Needed
- The Provided Address from the user
- The owner of the address
- The # of units the owner owns
- Documents
    - Business Documents
    - Rental licenses
- Any other information to help tie together a large picture of the owner of the address.
- IF any of the critical pieces of information are unable to be found, display that back to the user.


# Sources
Once the user provides the address, use the following tools to search for the various information above. Depending on what each source has, you may need to figure out the best next tool to use.

- property.phila.gov can provide details about the Owner.
    - If the owner is a business. See if there is a way via the other tools to find a name of someone who owns that business.
- The Developer Phila Gov portal has various APIs. Analyze them and see what is most useful for our project. https://developer.phila.gov/
- Files dos PA can provide different files related to a business entity. https://file.dos.pa.gov/search/business
- li.phila.gov for rental licenses and other documents related to the owner
- www.corporationwiki.com to find various information about a corportation is the owner is a corportation

# Tech
- Use standard, easy to understand design patterns.

# Iteration
Use 4403 Walnut Street as an address to work off as you iterate on the solution. Write good tests that can confidently confirm behavior of the TUI and be reliably used to ensure that different flows through the TUI work as expected.

# Finally
Overall, don't overengineer this. Keep it simple stupid. The complexity lies in when to use what tool based on what information we've been able to get and doing that in parallel when we can.


