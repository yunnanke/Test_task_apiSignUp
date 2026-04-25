from __future__ import annotations

import json
from copy import deepcopy

from django.http import JsonResponse
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import AccessRule, BusinessElement, Role, UserAccount, UserSession
from .permissions import check_permission, get_rule
from .serializers import (
    AccessRulesResponseSerializer,
    LoginRequestSerializer,
    LoginResponseSerializer,
    MessageSerializer,
    MissingFieldsSerializer,
    MockCollectionResponseSerializer,
    MockCreateSerializer,
    MockItemResponseSerializer,
    ProfileUpdateSerializer,
    RegisterRequestSerializer,
    RuleResponseSerializer,
    UserResponseSerializer,
    RuleUpdateSerializer,
)

INITIAL_MOCK_DATA = {
    "products": [
        {"id": 1, "name": "Keyboard", "owner_id": 2},
        {"id": 2, "name": "Monitor", "owner_id": 3},
    ],
    "orders": [
        {"id": 1, "name": "Order #1001", "owner_id": 2},
        {"id": 2, "name": "Order #1002", "owner_id": 3},
    ],
    "stores": [
        {"id": 1, "name": "Main Store", "owner_id": 1},
        {"id": 2, "name": "Branch Store", "owner_id": 1},
    ],
}
MOCK_DATA = deepcopy(INITIAL_MOCK_DATA)


def json_error(message: str, status: int) -> JsonResponse:
    return JsonResponse({"detail": message}, status=status)


def parse_json(request) -> dict:
    if not request.body:
        return {}
    try:
        return json.loads(request.body)
    except json.JSONDecodeError:
        raise ValueError("Invalid JSON payload.")


def user_to_dict(user: UserAccount) -> dict:
    return {
        "id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "middle_name": user.middle_name,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role.name,
        "is_active": user.is_active,
    }


def rule_to_dict(rule: AccessRule) -> dict:
    return {
        "id": rule.id,
        "role": rule.role.name,
        "element": rule.element.code,
        "can_read": rule.can_read,
        "can_read_all": rule.can_read_all,
        "can_create": rule.can_create,
        "can_update": rule.can_update,
        "can_update_all": rule.can_update_all,
        "can_delete": rule.can_delete,
        "can_delete_all": rule.can_delete_all,
    }


def require_authenticated_user(request):
    if not request.user:
        return json_error("Authentication credentials were not provided.", 401)
    if not request.user.is_active:
        return json_error("User account is inactive.", 403)
    return None


def require_access(request, element_code: str, action: str, owner_id: int | None = None):
    is_owner = owner_id is not None and request.user and request.user.id == owner_id
    result = check_permission(request.user, element_code, action, is_owner=is_owner)
    if result.allowed:
        return None
    return json_error(result.message, result.status)


@extend_schema(
    tags=["Authentication"],
    request=RegisterRequestSerializer,
    responses={
        201: OpenApiResponse(response=UserResponseSerializer, description="Registered user."),
        400: OpenApiResponse(response=MissingFieldsSerializer),
    },
)
@api_view(["POST"])
def register_view(request):
    try:
        payload = parse_json(request)
    except ValueError as exc:
        return json_error(str(exc), 400)

    required_fields = ["first_name", "last_name", "email", "password", "password_repeat"]
    missing_fields = [field for field in required_fields if not payload.get(field)]
    if missing_fields:
        return JsonResponse({"missing_fields": missing_fields}, status=400)
    if payload["password"] != payload["password_repeat"]:
        return json_error("Passwords do not match.", 400)
    if UserAccount.objects.filter(email=payload["email"]).exists():
        return json_error("User with this email already exists.", 400)

    user_role = Role.objects.get(name="user")
    user = UserAccount(
        first_name=payload["first_name"],
        last_name=payload["last_name"],
        middle_name=payload.get("middle_name", ""),
        email=payload["email"].lower(),
        role=user_role,
    )
    user.set_password(payload["password"])
    user.save()
    return Response({"user": user_to_dict(user)}, status=201)


@extend_schema(
    tags=["Authentication"],
    request=LoginRequestSerializer,
    responses={200: LoginResponseSerializer, 400: MessageSerializer, 403: MessageSerializer},
    examples=[
        OpenApiExample(
            "Login Example",
            value={"email": "user@example.com", "password": "User123!"},
            request_only=True,
        )
    ],
)
@api_view(["POST"])
def login_view(request):
    try:
        payload = parse_json(request)
    except ValueError as exc:
        return json_error(str(exc), 400)

    email = payload.get("email", "").lower()
    password = payload.get("password", "")
    user = UserAccount.objects.select_related("role").filter(email=email).first()
    if not user or not user.check_password(password):
        return json_error("Invalid email or password.", 400)
    if not user.is_active:
        return json_error("User account is inactive.", 403)

    session = UserSession.create_for_user(user)
    response = JsonResponse(
        {
            "token": session.token,
            "expires_at": session.expires_at.isoformat(),
            "user": user_to_dict(user),
        }
    )
    response.set_cookie(
        "sessionid",
        session.token,
        httponly=True,
        samesite="Lax",
        expires=session.expires_at,
    )
    return response


@extend_schema(
    tags=["Authentication"],
    operation_id="auth_logout",
    request=None,
    responses={200: MessageSerializer, 401: MessageSerializer, 403: MessageSerializer},
)
@api_view(["POST"])
def logout_view(request):
    auth_error = require_authenticated_user(request)
    if auth_error:
        return auth_error

    if request.session_record:
        request.session_record.is_active = False
        request.session_record.save(update_fields=["is_active"])

    response = JsonResponse({"detail": "Logged out successfully."})
    response.delete_cookie("sessionid")
    return response


@extend_schema(
    tags=["Authentication"],
    request=ProfileUpdateSerializer,
    responses={200: UserResponseSerializer, 400: MessageSerializer, 401: MessageSerializer, 403: MessageSerializer},
)
@api_view(["GET", "PATCH", "DELETE"])
def profile_view(request):
    auth_error = require_authenticated_user(request)
    if auth_error:
        return auth_error

    if request.method == "GET":
        return Response({"user": user_to_dict(request.user)})

    if request.method == "PATCH":
        try:
            payload = parse_json(request)
        except ValueError as exc:
            return json_error(str(exc), 400)

        for field in ["first_name", "last_name", "middle_name"]:
            if field in payload:
                setattr(request.user, field, payload[field])
        if "email" in payload:
            new_email = payload["email"].lower()
            if UserAccount.objects.exclude(id=request.user.id).filter(email=new_email).exists():
                return json_error("User with this email already exists.", 400)
            request.user.email = new_email
        if "password" in payload:
            request.user.set_password(payload["password"])
        request.user.save()
        return Response({"user": user_to_dict(request.user)})

    if request.method == "DELETE":
        request.user.is_active = False
        request.user.save(update_fields=["is_active"])
        UserSession.objects.filter(user=request.user, is_active=True).update(is_active=False)
        response = JsonResponse({"detail": "Account deactivated."})
        response.delete_cookie("sessionid")
        return response

    return json_error("Method not allowed.", 405)


def serialize_rule_list():
    rules = (
        AccessRule.objects.select_related("role", "element")
        .order_by("role__name", "element__code")
    )
    return [rule_to_dict(rule) for rule in rules]


@extend_schema(
    tags=["Authorization"],
    operation_id="access_rules_list",
    request=None,
    responses={200: AccessRulesResponseSerializer, 401: MessageSerializer, 403: MessageSerializer},
)
@api_view(["GET"])
def access_rules_view(request):
    admin_access_error = require_access(request, "access_rules", "read")
    if admin_access_error:
        return admin_access_error

    return Response(
        {
            "rules": serialize_rule_list(),
            "roles": list(Role.objects.values("id", "name", "description")),
            "elements": list(BusinessElement.objects.values("id", "code", "name")),
        }
    )


@extend_schema(
    tags=["Authorization"],
    operation_id="access_rules_update",
    request=RuleUpdateSerializer,
    responses={200: RuleResponseSerializer, 400: MessageSerializer, 401: MessageSerializer, 403: MessageSerializer, 404: MessageSerializer},
)
@api_view(["PATCH"])
def access_rule_detail_view(request, rule_id: int):
    admin_access_error = require_access(request, "access_rules", "update")
    if admin_access_error:
        return admin_access_error

    try:
        payload = parse_json(request)
    except ValueError as exc:
        return json_error(str(exc), 400)

    rule = AccessRule.objects.select_related("role", "element").filter(id=rule_id).first()
    if not rule:
        return json_error("Rule not found.", 404)

    editable_fields = [
        "can_read",
        "can_read_all",
        "can_create",
        "can_update",
        "can_update_all",
        "can_delete",
        "can_delete_all",
    ]
    for field in editable_fields:
        if field in payload:
            setattr(rule, field, bool(payload[field]))
    rule.save()
    return Response({"rule": rule_to_dict(rule)})


def get_resource_bucket(element_code: str):
    if element_code not in MOCK_DATA:
        return None
    return MOCK_DATA[element_code]


@extend_schema(
    tags=["Resources"],
    operation_id="resources_collection",
    request=MockCreateSerializer,
    responses={200: MockCollectionResponseSerializer, 201: MockItemResponseSerializer, 401: MessageSerializer, 403: MessageSerializer, 404: MessageSerializer},
)
@api_view(["GET", "POST"])
def mock_resource_collection_view(request, element_code: str):
    auth_error = require_authenticated_user(request)
    if auth_error:
        return auth_error

    bucket = get_resource_bucket(element_code)
    if bucket is None:
        return json_error("Resource not found.", 404)

    rule = get_rule(request.user, element_code)
    if not rule:
        return json_error("Forbidden.", 403)

    if request.method == "GET":
        if rule.can_read_all:
            items = bucket
        elif rule.can_read:
            items = [item for item in bucket if item["owner_id"] == request.user.id]
        else:
            return json_error("Forbidden.", 403)
        return Response({"items": items})

    if request.method == "POST":
        create_error = require_access(request, element_code, "create")
        if create_error:
            return create_error
        try:
            payload = parse_json(request)
        except ValueError as exc:
            return json_error(str(exc), 400)
        new_item = {
            "id": max((item["id"] for item in bucket), default=0) + 1,
            "name": payload.get("name", f"{element_code[:-1].title()} #{len(bucket) + 1}"),
            "owner_id": request.user.id,
        }
        bucket.append(new_item)
        return Response({"item": new_item}, status=201)


@extend_schema(
    tags=["Resources"],
    operation_id="resources_detail",
    request=MockCreateSerializer,
    responses={200: MockItemResponseSerializer, 401: MessageSerializer, 403: MessageSerializer, 404: MessageSerializer},
)
@api_view(["GET", "PATCH", "DELETE"])
def mock_resource_detail_view(request, element_code: str, item_id: int):
    auth_error = require_authenticated_user(request)
    if auth_error:
        return auth_error

    bucket = get_resource_bucket(element_code)
    if bucket is None:
        return json_error("Resource not found.", 404)

    item = next((entry for entry in bucket if entry["id"] == item_id), None)
    if not item:
        return json_error("Item not found.", 404)

    if request.method == "GET":
        read_error = require_access(request, element_code, "read", owner_id=item["owner_id"])
        if read_error:
            return read_error
        return Response({"item": item})

    if request.method == "PATCH":
        update_error = require_access(request, element_code, "update", owner_id=item["owner_id"])
        if update_error:
            return update_error
        try:
            payload = parse_json(request)
        except ValueError as exc:
            return json_error(str(exc), 400)
        item["name"] = payload.get("name", item["name"])
        return Response({"item": item})

    if request.method == "DELETE":
        delete_error = require_access(request, element_code, "delete", owner_id=item["owner_id"])
        if delete_error:
            return delete_error
        bucket.remove(item)
        return Response({"detail": "Item deleted."})
