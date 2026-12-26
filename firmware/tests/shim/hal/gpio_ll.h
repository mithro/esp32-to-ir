#pragma once
#include <cstdint>
extern int GPIO;
void gpio_ll_set_level(int *, uint32_t pin, uint32_t level);
