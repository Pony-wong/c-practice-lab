#include <stdio.h>

int main(void) {
    int day, hour;
    scanf("%d %d", &day, &hour);
    int start = 8, end = 22;
    if (day >= 6) {
        start = 9;
        end = 18;
    }
    if (hour >= start && hour <= end) {
        printf("open\n");
    } else {
        printf("closed\n");
    }
    return 0;
}
