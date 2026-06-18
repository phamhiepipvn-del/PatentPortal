from django import forms


class ExcelUploadForm(forms.Form):
    file = forms.FileField(
        label="Excel File",
        help_text="Select an .xlsx file",
        widget=forms.FileInput(attrs={"accept": ".xlsx", "class": "block w-full text-sm text-gray-500 dark:text-gray-400 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-indigo-50 dark:file:bg-indigo-900 file:text-indigo-700 dark:file:text-indigo-200 hover:file:bg-indigo-100 dark:hover:file:bg-indigo-800"}),
    )
    sheet_index = forms.IntegerField(
        label="Sheet number",
        initial=2,
        min_value=1,
        help_text="1-based sheet index (default: 2)",
        widget=forms.NumberInput(attrs={"class": "w-24 border border-gray-300 dark:border-gray-600 rounded-lg px-3 py-2 focus:ring-2 focus:ring-indigo-500 dark:bg-gray-700 dark:text-gray-200", "value": 2}),
    )


class EpoSearchForm(forms.Form):
    publication_number = forms.CharField(
        label="Publication Number",
        max_length=100,
        widget=forms.TextInput(attrs={"class": "w-full border border-gray-300 dark:border-gray-600 rounded-lg px-3 py-2 focus:ring-2 focus:ring-indigo-500 dark:bg-gray-700 dark:text-gray-200", "placeholder": "e.g., EP1234567A1"}),
    )
