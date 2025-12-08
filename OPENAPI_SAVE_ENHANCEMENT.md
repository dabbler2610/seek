# OpenAPI Test Generator Enhancement

## Overview
The OpenAPI Test Generator agent now streams test generation and prompts users to save the generated tests with a file path selector.

## Features

### 1. Progressive Streaming
- Tests are streamed from the LLM in real-time
- Users see the generation progress as it happens
- All generated content is collected for saving
- **Content is properly escaped** to prevent Rich markup parsing errors

### 2. Interactive Save Prompt
- After generation completes, users are prompted to save the tests
- A modal dialog appears with:
  - File browser to select target directory
  - Input field for filename (pre-filled with default)
  - Save and Cancel buttons

### 3. File Path Selection
- Navigate through directories using arrow keys
- Select destination folder by highlighting it
- Edit filename in the input field
- Confirm with "Save" button or cancel with "Cancel" button or Esc key

## Bug Fixes

### Markup Parsing Error (Fixed)
**Issue**: Generated code containing quotes, brackets, or other special characters caused Rich markup parsing errors like:
```
❌ ERROR
Expected markup value (found '",').
```

**Solution**: All streamed content is now escaped using `rich.markup.escape()` before display. This prevents markup parsing errors while preserving the actual content for saving.

**Implementation**:
```python
from rich.markup import escape

# In _render_chunk method
escaped_content = escape(section_data["content"])
formatted_content = f"[bold #FFEFD5]{section_header}[/bold #FFEFD5]\n{escaped_content}"
```

This ensures:
- Square brackets `[]` are escaped to `\[]`
- Content displays correctly in the UI
- Original unescaped content is saved to file
- No more markup parsing errors regardless of code content

## Usage

### Example 1: Inline OpenAPI Spec
```
generate tests for this api:

```yaml
openapi: 3.0.0
info:
  title: Sample API
  version: 1.0.0
paths:
  /users:
    get:
      summary: Get all users
      responses:
        '200':
          description: Success
```
```

### Example 2: Using File Picker
1. Type: `generate tests for @`
2. File picker opens automatically (@ triggers it)
3. Navigate and select your OpenAPI spec file (e.g., `test_sample_api.yaml`)
4. Press Enter to confirm
5. Tests will be generated and save prompt appears

### Example 3: Direct File Path
```
generate tests for ./test_sample_api.yaml
```

## Save Modal Controls

### Keyboard
- **↑/↓**: Navigate directory tree
- **Enter** (on tree): Select directory
- **Tab**: Switch between tree, filename input, and buttons
- **Enter** (on Save button): Confirm and save file
- **Esc**: Cancel save operation

### Mouse
- Click directories in tree to navigate
- Edit filename in input field
- Click "Save" to confirm
- Click "Cancel" to abort

## Implementation Details

### New Components

#### 1. FileSaveModal Widget (`appUI.py`)
- Container with directory tree, filename input, and buttons
- Styled to match seekcli theme
- Keyboard navigation support

#### 2. StreamChunk Type: `save_prompt`
- Special chunk type yielded by agents when content is ready to save
- Includes metadata:
  - `content`: The generated code/text to save
  - `default_filename`: Suggested filename

#### 3. Event Handlers
- `on_button_pressed`: Handle Save/Cancel button clicks
- `_show_file_save_modal`: Display modal with content
- `_handle_file_save_confirm`: Save file to selected path
- `_handle_file_save_cancel`: Cancel and close modal

### Modified Components

#### OpenAPITestGeneratorAgent
- Removed automatic file saving
- Streams test generation to UI
- Yields `save_prompt` chunk with generated content
- Users decide where to save (or not save at all)

#### AppUI._render_chunk
- Added handler for `save_prompt` chunk type
- Displays success message and opens save modal
- Modal is dynamically mounted when needed

## CSS Styling

New styles in `main.tcss`:
- `FileSaveModal` container with overlay positioning
- Theme-consistent colors (#FFEFD5, #E1F7D5, rgb(40,42,54))
- Button styling with proper spacing
- Input field styling with focus states
- Directory tree styling matching FilePickerModal

## Error Handling

- Invalid paths show error messages
- Missing content prevents save operation
- File write errors display friendly messages
- Modal can be cancelled at any time without side effects

## Testing

Use the provided test files:
1. `test_save_modal.py` - Tests modal creation
2. `test_sample_api.yaml` - Sample OpenAPI spec for testing

Run seekcli and try:
```bash
poetry run seekcli
```

Then type:
```
generate tests for @
```

Or:
```
generate tests for ./test_sample_api.yaml
```

## Future Enhancements

Potential improvements:
- File overwrite confirmation
- Preview generated content before saving
- Multiple file format options (not just .py)
- Remember last saved directory
- Keyboard shortcuts in modal (Ctrl+S to save)
