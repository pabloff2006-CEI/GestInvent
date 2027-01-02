
"""Servicios para gestionar los movimientos y las existencias del inventario."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
import logging

from .models import Movement, MovementLine, Stock

logger = logging.getLogger(__name__)

@transaction.atomic
def register_movement(*, movement, lines):
    """Registra un movimiento y actualiza las existencias de forma atómica.

    Args:
        movement: Movimiento que se va a registrar.
        lines: Líneas de productos que componen el movimiento.

    Returns:
        Movement: Movimiento registrado correctamente.

    Raises:
        ValidationError: Si el movimiento o sus líneas no son válidos, no
            contiene productos o no existen existencias suficientes.
    """

    if not movement._state.adding:
        raise ValidationError(
            "Este movimiento ya está registrado."
        )

    lines = list(lines)

    if not lines:
        raise ValidationError(
            "El movimiento debe contener al menos un producto."
        )

    movement.full_clean()
    movement.save()

    incoming = {}
    outgoing = {}
    adjusted_locations = set()

    for line in lines:
        if not line._state.adding:
            raise ValidationError(
                "No se pueden reutilizar líneas de movimientos anteriores."
            )

        line.movement = movement
        line.full_clean()
        line.save()

        if movement.movement_type == Movement.Type.ENTRY:
            key = (line.product_id, line.destination_id)
            incoming[key] = incoming.get(key, 0) + line.quantity

        elif movement.movement_type == Movement.Type.EXIT:
            key = (line.product_id, line.origin_id)
            outgoing[key] = outgoing.get(key, 0) + line.quantity

        elif movement.movement_type == Movement.Type.TRANSFER:
            origin_key = (line.product_id, line.origin_id)
            destination_key = (line.product_id, line.destination_id)

            outgoing[origin_key] = (
                outgoing.get(origin_key, 0) + line.quantity
            )

            incoming[destination_key] = (
                incoming.get(destination_key, 0) + line.quantity
            )

        elif movement.movement_type == Movement.Type.ADJUSTMENT:
            key = (line.product_id, line.location_id)

            if line.adjustment_direction == MovementLine.AdjustmentDirection.INCREASE:
                incoming[key] = incoming.get(key, 0) + line.quantity
            else:
                outgoing[key] = outgoing.get(key, 0) + line.quantity

            adjusted_locations.add(key)

    affected_keys = set(incoming) | set(outgoing)

    ordered_keys = sorted(
        affected_keys,
        key=lambda item: (str(item[0]), str(item[1]))
    )

    for product_id, location_id in ordered_keys:
        key = (product_id, location_id)

        if incoming.get(key, 0) > 0:
            Stock.objects.get_or_create(
                product_id=product_id,
                location_id=location_id
            )

    for product_id, location_id in ordered_keys:
        key = (product_id, location_id)

        try:
            stock = Stock.objects.select_for_update().get(
                product_id=product_id,
                location_id=location_id
            )
        except Stock.DoesNotExist:
            raise ValidationError(
                "No existen existencias suficientes para realizar la operación."
            )

        quantity_out = outgoing.get(key, 0)
        quantity_in = incoming.get(key, 0)

        if stock.quantity < quantity_out:
            raise ValidationError(
                f"No hay existencias suficientes de "
                f"{stock.product.code} en {stock.location.code}."
            )

        stock.quantity += quantity_in - quantity_out

        update_fields = ["quantity"]

        if key in adjusted_locations:
            stock.date_last_count = timezone.localdate()
            update_fields.append("date_last_count")

        stock.save(update_fields=update_fields)

    # #########################################
    #             REGISTRO DE LOGS            #
    # #########################################

    movement_id = str(movement.pk)
    movement_type = movement.get_movement_type_display()

    username = (
        movement.created_by.get_username()
        if movement.created_by
        else "desconocido"
    )

    line_details = [
        f"{line.product.code} x {line.quantity}"
        for line in lines
    ]

    pickup_details = []

    if movement.source == Movement.Source.INSTALLER_PICKUP:
        for line in lines:
            pickup_details.append({
                "product": line.product.code,
                "quantity": line.quantity,
                "location": (
                    line.origin.code
                    if line.origin_id
                    else "desconocida"
                ),
            })

    def write_movement_logs():

        logger.info(
            "Movimiento registrado | id=%s | tipo=%s | usuario=%s | productos=%s",
            movement_id,
            movement_type,
            username,
            ", ".join(line_details)
        )

        for pickup in pickup_details:
            logger.info(
                "Recogida de instalador | usuario=%s | producto=%s | cantidad=%s | localizacion=%s | movimiento=%s",
                username,
                pickup["product"],
                pickup["quantity"],
                pickup["location"],
                movement_id
            )

    transaction.on_commit(write_movement_logs)

    return movement
