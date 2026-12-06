## MODIFIED Requirements

### Requirement: Who Can Suggest
Suggesting a value SHALL be open to a role only where that role may edit the photo's labels at the photo's current stage; admins may suggest at every stage. AI checks SHALL be rate-limited per user, and anonymous requests SHALL get 401.

#### Scenario: Architect suggests
- **WHEN** an architect suggests a new style
- **THEN** the suggestion is saved, but no value is created until an approver accepts it

#### Scenario: Too many checks
- **WHEN** a user sends more than 10 suggestions that need the AI within a minute
- **THEN** further ones are refused with 429 until the minute passes

#### Scenario: Suggesting on a closed stage
- **WHEN** an architect suggests a new style for a photo in "Chờ biên tập"
- **THEN** the server answers 409 and no suggestion is saved
