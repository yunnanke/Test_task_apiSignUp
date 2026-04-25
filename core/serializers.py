from rest_framework import serializers


class UserSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    middle_name = serializers.CharField(allow_blank=True)
    full_name = serializers.CharField()
    email = serializers.EmailField()
    role = serializers.CharField()
    is_active = serializers.BooleanField()


class UserResponseSerializer(serializers.Serializer):
    user = UserSerializer()


class RegisterRequestSerializer(serializers.Serializer):
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    middle_name = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField()
    password = serializers.CharField()
    password_repeat = serializers.CharField()


class LoginRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()


class LoginResponseSerializer(serializers.Serializer):
    token = serializers.CharField()
    expires_at = serializers.DateTimeField()
    user = UserSerializer()


class ProfileUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=False)
    last_name = serializers.CharField(required=False)
    middle_name = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False)
    password = serializers.CharField(required=False)


class MessageSerializer(serializers.Serializer):
    detail = serializers.CharField()


class MissingFieldsSerializer(serializers.Serializer):
    missing_fields = serializers.ListField(child=serializers.CharField())


class RuleSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    role = serializers.CharField()
    element = serializers.CharField()
    can_read = serializers.BooleanField()
    can_read_all = serializers.BooleanField()
    can_create = serializers.BooleanField()
    can_update = serializers.BooleanField()
    can_update_all = serializers.BooleanField()
    can_delete = serializers.BooleanField()
    can_delete_all = serializers.BooleanField()


class RoleSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    description = serializers.CharField(allow_blank=True)


class ElementSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    code = serializers.CharField()
    name = serializers.CharField()


class AccessRulesResponseSerializer(serializers.Serializer):
    rules = RuleSerializer(many=True)
    roles = RoleSerializer(many=True)
    elements = ElementSerializer(many=True)


class RuleUpdateSerializer(serializers.Serializer):
    can_read = serializers.BooleanField(required=False)
    can_read_all = serializers.BooleanField(required=False)
    can_create = serializers.BooleanField(required=False)
    can_update = serializers.BooleanField(required=False)
    can_update_all = serializers.BooleanField(required=False)
    can_delete = serializers.BooleanField(required=False)
    can_delete_all = serializers.BooleanField(required=False)


class RuleResponseSerializer(serializers.Serializer):
    rule = RuleSerializer()


class MockItemSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    owner_id = serializers.IntegerField()


class MockCollectionResponseSerializer(serializers.Serializer):
    items = MockItemSerializer(many=True)


class MockItemResponseSerializer(serializers.Serializer):
    item = MockItemSerializer()


class MockCreateSerializer(serializers.Serializer):
    name = serializers.CharField(required=False)
