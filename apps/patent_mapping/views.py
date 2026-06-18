import json
import requests
import os
import tempfile
from pathlib import Path
from datetime import datetime
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.conf import settings
from django.contrib import messages
from django.urls import reverse
from apps.accounts.utils import log_activity
from .forms import ExcelUploadForm, EpoSearchForm
from .utils import read_excel_to_records, get_epo_service, IMPORT_OK
from lib.repositories import conversions, patent_searches, saved_searches


@login_required
def upload_view(request):
    if not IMPORT_OK:
        messages.error(request, "PatentFamilyMapping package not configured. Contact admin.")
        return render(request, "patent_mapping/upload.html", {"form": ExcelUploadForm()})

    success = None
    download_url = None
    preview_url = None
    processing = False
    processing_id = None
    processing_total = 0

    if request.method == "POST":
        form = ExcelUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = request.FILES["file"]
            if not uploaded_file.name.endswith(".xlsx"):
                messages.error(request, "Please upload an .xlsx file.")
                return render(request, "patent_mapping/upload.html", {"form": form})

            temp_fd, temp_path = tempfile.mkstemp(suffix=".xlsx")
            os.close(temp_fd)
            try:
                with open(temp_path, "wb") as f:
                    for chunk in uploaded_file.chunks():
                        f.write(chunk)
                sheet_index = form.cleaned_data["sheet_index"]
                records = read_excel_to_records(temp_path, sheet_index=sheet_index)

                conversion = conversions.create({
                    "uid": request.user.uid,
                    "user_email": request.user.email,
                    "file_name": uploaded_file.name,
                    "sheet_index": sheet_index,
                    "record_count": len(records),
                    "output_json": records,
                    "status": "PROCESSING",
                    "is_favorite": False,
                })
                log_activity(request.user.uid, request.user.email, "UPLOAD", f"{uploaded_file.name} — {len(records)} records")
                from .tasks import run_enrichment
                run_enrichment(conversion["id"])
                return redirect(f"{reverse('patent_mapping:upload')}?processing=1&id={conversion['id']}")
            except Exception as e:
                messages.error(request, f"Conversion error: {e}")
                return render(request, "patent_mapping/upload.html", {"form": form})
            finally:
                if temp_path and os.path.exists(temp_path):
                    os.unlink(temp_path)
    else:
        done = request.GET.get("done")
        cid = request.GET.get("id")
        processing = request.GET.get("processing")
        if processing and cid:
            try:
                conversion = conversions.get(cid, owner_field="uid", owner_uid=request.user.uid)
                if conversion["status"] == "COMPLETED":
                    return redirect(f"{reverse('patent_mapping:upload')}?done=1&id={cid}")
                if conversion["status"] == "FAILED":
                    messages.error(request, "Conversion failed. Please try again.")
                    return redirect("patent_mapping:upload")
                processing_id = cid
                processing_total = conversion.get("record_count", 0)
            except Exception:
                pass
        elif done and cid:
            try:
                conversion = conversions.get(cid, owner_field="uid", owner_uid=request.user.uid)
                success = f"{conversion['record_count']} records converted from sheet #{conversion['sheet_index']}"
                download_url = reverse("patent_mapping:download", args=[conversion["id"]])
                preview_url = reverse("patent_mapping:preview", args=[conversion["id"]])
            except Exception:
                pass
        form = ExcelUploadForm()

    return render(request, "patent_mapping/upload.html", {
        "form": form,
        "success": success,
        "download_url": download_url,
        "preview_url": preview_url,
        "processing": processing,
        "processing_id": processing_id,
        "processing_total": processing_total,
    })


@login_required
def done_view(request, conversion_id):
    try:
        conversion = conversions.get(conversion_id, owner_field="uid", owner_uid=request.user.uid)
        if conversion.get("status") != "COMPLETED":
            messages.warning(request, "This conversion has not completed yet.")
            return redirect("patent_mapping:upload")
    except Exception:
        messages.error(request, "Conversion not found.")
        return redirect("patent_mapping:upload")
    return render(request, "patent_mapping/done.html", {
        "conversion": conversion,
        "download_url": reverse("patent_mapping:download", args=[conversion["id"]]),
    })


@login_required
def preview_view(request, conversion_id):
    conversion = conversions.get(conversion_id, owner_field="uid", owner_uid=request.user.uid)
    records = conversion.get("output_json") or []
    headers = list(records[0].keys()) if records else []
    return render(request, "patent_mapping/preview.html", {
        "conversion": conversion,
        "headers": headers,
        "records": records,
    })


@login_required
def delete_conversion(request, conversion_id):
    conversion = conversions.get(conversion_id, owner_field="uid", owner_uid=request.user.uid)
    log_activity(request.user.uid, request.user.email, "DELETE", conversion.get("file_name", ""))
    conversions.delete(conversion_id)
    messages.success(request, f"Conversion '{conversion.get('file_name')}' deleted.")
    return redirect("patent_mapping:history")


@login_required
def toggle_favorite(request, conversion_id):
    conversion = conversions.get(conversion_id, owner_field="uid", owner_uid=request.user.uid)
    new_val = not conversion.get("is_favorite", False)
    conversions.update(conversion_id, {"is_favorite": new_val})
    conversion["is_favorite"] = new_val
    from django.template.loader import render_to_string
    html = render_to_string("patent_mapping/_star.html", {"conversion": conversion})
    return HttpResponse(html)


@login_required
def compare_view(request):
    a_id = request.GET.get("a")
    b_id = request.GET.get("b")
    conv_a = conversions.get(a_id, owner_field="uid", owner_uid=request.user.uid) if a_id else None
    conv_b = conversions.get(b_id, owner_field="uid", owner_uid=request.user.uid) if b_id else None

    diffs_a = []
    diffs_b = []
    headers = []

    if conv_a and conv_b and conv_a.get("output_json") and conv_b.get("output_json"):
        records_a = conv_a["output_json"]
        records_b = conv_b["output_json"]
        headers = list(records_a[0].keys()) if records_a else []
        max_rows = min(len(records_a), len(records_b))
        for i in range(max_rows):
            row_a = records_a[i]
            row_b = records_b[i]
            differing = [h for h in headers if str(row_a.get(h, '')) != str(row_b.get(h, ''))]
            diffs_a.append(differing)
            diffs_b.append(differing)
        for _ in range(max_rows, len(records_a)):
            diffs_a.append(list(headers))
        for _ in range(max_rows, len(records_b)):
            diffs_b.append(list(headers))
    elif conv_a and conv_a.get("output_json"):
        headers = list(conv_a["output_json"][0].keys()) if conv_a["output_json"] else []

    return render(request, "patent_mapping/compare.html", {
        "conv_a": conv_a,
        "conv_b": conv_b,
        "headers": headers,
        "diffs_a": diffs_a,
        "diffs_b": diffs_b,
    })


@login_required
def bulk_delete(request):
    if request.method != "POST":
        return redirect("patent_mapping:history")
    doc_ids = request.POST.getlist("conversion_ids")
    conversions.batch_delete(doc_ids)
    log_activity(request.user.uid, request.user.email, "BULK_DELETE", f"{len(doc_ids)} conversions")
    messages.success(request, f"Deleted {len(doc_ids)} conversion(s).")
    return redirect("patent_mapping:history")


@login_required
def download_view(request, conversion_id):
    conversion = conversions.get(conversion_id, owner_field="uid", owner_uid=request.user.uid)
    json_str = json.dumps(conversion.get("output_json", []), indent=2, ensure_ascii=False)
    log_activity(request.user.uid, request.user.email, "DOWNLOAD", conversion.get("file_name", ""))
    response = HttpResponse(json_str, content_type="application/json")
    response["Content-Disposition"] = f'attachment; filename="{conversion.get("file_name")}.json"'
    return response


@login_required
def history_view(request):
    search = request.GET.get("q", "").strip()
    favorites_only = request.GET.get("favorites", "")
    date_from = request.GET.get("from", "").strip()
    date_to = request.GET.get("to", "").strip()
    sort = request.GET.get("sort", "-created_at")
    allowed_sorts = {"file_name", "-file_name", "record_count", "-record_count", "created_at", "-created_at"}
    sort = sort if sort in allowed_sorts else "-created_at"

    date_from_dt = datetime.strptime(date_from, "%Y-%m-%d") if date_from else None
    date_to_dt = datetime.strptime(date_to, "%Y-%m-%d").replace(hour=23, minute=59, second=59) if date_to else None

    records = conversions.list(
        uid=request.user.uid,
        sort=sort,
        search=search or None,
        favorites_only=bool(favorites_only),
        date_from=date_from_dt,
        date_to=date_to_dt,
        exclude_status="PROCESSING",
    )

    page = int(request.GET.get("page", 1))
    paged, current_page, pages, total = conversions.paginate(records, page)

    return render(request, "patent_mapping/history.html", {
        "conversions": paged,
        "page": current_page,
        "pages": pages,
        "search": search,
        "date_from": date_from,
        "date_to": date_to,
        "sort": sort,
        "favorites_only": favorites_only,
    })


@login_required
def epo_search_view(request):
    if not IMPORT_OK:
        messages.error(request, "PatentFamilyMapping package not configured. Contact admin.")
        return render(request, "patent_mapping/epo_search.html", {"form": EpoSearchForm()})

    result = None
    if request.method == "POST":
        form = EpoSearchForm(request.POST)
        if form.is_valid():
            pub_number = form.cleaned_data["publication_number"]
            try:
                service = get_epo_service()
                result = service.get_patent_publication(pub_number)
                patent_searches.create({
                    "uid": request.user.uid,
                    "query": pub_number,
                    "result": result[:5000],
                })
                log_activity(request.user.uid, request.user.email, "EPO_SEARCH", pub_number)
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 404:
                    messages.error(request, f"Publication number '{pub_number}' not found in EPO database.")
                else:
                    messages.error(request, f"EPO API error ({e.response.status_code}): {e}")
            except Exception as e:
                messages.error(request, f"EPO search error: {e}")
    else:
        form = EpoSearchForm()

    history = patent_searches.list_by_uid(request.user.uid)
    saved = saved_searches.list_by_uid(request.user.uid)
    last_query = request.POST.get("publication_number", "")
    return render(request, "patent_mapping/epo_search.html", {
        "form": form,
        "result": result,
        "history": history,
        "saved_searches": saved,
        "last_query": last_query,
    })


@login_required
def save_search(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        query = request.POST.get("query", "").strip()
        if name and query:
            saved_searches.create({"uid": request.user.uid, "name": name, "query": query})
            messages.success(request, f"Search '{name}' saved.")
    return redirect("patent_mapping:epo_search")


@login_required
def delete_saved_search(request, search_id):
    search = saved_searches.get(search_id, owner_field="uid", owner_uid=request.user.uid)
    saved_searches.delete(search_id)
    messages.success(request, "Saved search deleted.")
    return redirect("patent_mapping:epo_search")


@login_required
def conversion_status(request, conversion_id):
    try:
        conversion = conversions.get(conversion_id, owner_field="uid", owner_uid=request.user.uid)
        return JsonResponse({"status": conversion["status"]})
    except Exception:
        return JsonResponse({"status": "UNKNOWN"})
